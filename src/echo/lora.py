"""LoRA and QLoRA adaptation of Whisper on the training partition.

Interface
- load_config(path): a LoRA configuration from configs/lora/, with defaults
  filled in.
- early_stop_subset(clips, fraction, seed): a fixed share of the validation
  clips, the same share from every speaker or programme, chosen with the seed.
- train(config, train_clips, val_clips, out_dir): one training run. Early
  stopping evaluates on early_stop_subset(val_clips) every eval_every steps
  and saves the adapter with the lowest strict WER there to out_dir/best. That
  adapter is then scored once on all validation clips ("full_val_wer", the
  number used to select between runs). Returns the best step, both WERs, the
  untrained model's WER on the subset, the curve, and peak GPU memory for
  training and for validation decoding separately.

The config (base model and optional pinned revision, rank, target modules, learning rate, maximum steps,
seed, quantization and extra data sources) is a JSON file in configs/lora/.

- "quantization": null trains LoRA on full-precision base weights; "4bit"
  trains QLoRA: the frozen base model is loaded in 4-bit NF4 with double
  quantization and bf16 compute (Dettmers et al., 2023), and only the LoRA
  weights are trained. Needs the bitsandbytes package.
- "extra_sources": training-only data added to the default training sources
  (natural speech and public programmes), from echo.corpus.EXTRA_SOURCES
  ("read", "free", "tts"). Empty by default.

Early stopping and model selection use validation speakers only; the test partition is never passed in. Validation
decoding uses the fixed protocol settings. Logging through echo.records is
done by scripts/07_train_lora.py, including failed runs.
"""

import json
import math
import random
import time
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import WhisperForConditionalGeneration, WhisperProcessor

from echo import corpus, records
from echo.asr import generation_settings
from echo.audio import load
from echo.scoring import score

DEFAULTS = {
    "base_model": "openai/whisper-small",
    "revision": None,
    "rank": 16,
    "alpha": 32,
    "dropout": 0.05,
    "target_modules": ["q_proj", "v_proj"],
    "learning_rate": 5e-4,
    "warmup_steps": 50,
    "batch_size": 4,
    "grad_accum": 2,
    "max_steps": 1000,
    "eval_every": 100,
    "patience": 3,
    "eval_batch_size": 8,
    "seed": 42,
    "quantization": None,
    "extra_sources": [],
    "early_stop_fraction": 1 / 3,
}


def load_config(path):
    cfg = {**DEFAULTS, **json.loads(Path(path).read_text(encoding="utf-8"))}
    cfg["name"] = Path(path).stem
    if cfg["quantization"] not in (None, "4bit"):
        raise ValueError(f"unknown quantization {cfg['quantization']!r}")
    unknown = set(cfg["extra_sources"]) - set(corpus.EXTRA_SOURCES)
    if unknown:
        raise ValueError(f"unknown extra sources {sorted(unknown)}")
    return cfg


def early_stop_subset(clips, fraction, seed):
    by_unit = {}
    for c in clips:
        by_unit.setdefault(c["speaker_id"], []).append(c)
    rng = random.Random(seed)
    subset = []
    for unit in sorted(by_unit):
        group = sorted(by_unit[unit], key=lambda c: c["clip_id"])
        subset += rng.sample(group, max(1, math.ceil(fraction * len(group))))
    return sorted(subset, key=lambda c: c["clip_id"])


def _load_base(config, device):
    """The base model, full precision or 4-bit, ready for adapter training."""
    name = config["base_model"]
    if config["quantization"] == "4bit":
        from peft import prepare_model_for_kbit_training
        from transformers import BitsAndBytesConfig
        if device != "cuda":
            raise RuntimeError("QLoRA needs a CUDA GPU")
        bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                 bnb_4bit_use_double_quant=True,
                                 bnb_4bit_compute_dtype=torch.bfloat16)
        model = WhisperForConditionalGeneration.from_pretrained(
            name, revision=config["revision"], quantization_config=bnb, device_map={"": 0},
            torch_dtype=torch.bfloat16)
        model.config.use_cache = False
        return prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    # Full precision explicitly: transformers loads a checkpoint in its stored dtype, and Turbo is stored
    # in float16 while Small and Medium are float32.
    model = WhisperForConditionalGeneration.from_pretrained(name, revision=config["revision"],
                                                            torch_dtype=torch.float32).to(device)
    model.config.use_cache = False
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    return model


def _encode(processor, clips, device):
    feats = processor.feature_extractor([load(c["wav_path"]) for c in clips], sampling_rate=16000,
                                        return_tensors="pt").input_features.to(device)
    tok = processor.tokenizer([c["reference"] for c in clips], padding=True, return_tensors="pt")
    labels = tok.input_ids.masked_fill(tok.attention_mask == 0, -100)
    # The model prepends the decoder start token itself.
    start = processor.tokenizer.convert_tokens_to_ids("<|startoftranscript|>")
    if (labels[:, 0] == start).all():
        labels = labels[:, 1:]
    return feats, labels.to(device)


@torch.no_grad()
def _val_score(model, processor, clips, batch_size, device):
    """Strict scores of the model on clips under the fixed decoding settings."""
    model.eval()
    settings = generation_settings()
    hyps = []
    for i in range(0, len(clips), batch_size):
        chunk = clips[i:i + batch_size]
        feats = processor.feature_extractor([load(c["wav_path"]) for c in chunk], sampling_rate=16000,
                                            return_tensors="pt").input_features.to(device)
        with torch.autocast("cuda", dtype=torch.bfloat16, enabled=device == "cuda"):
            ids = model.generate(input_features=feats, use_cache=True, **settings)
        hyps += [t.strip() for t in processor.batch_decode(ids, skip_special_tokens=True)]
    model.train()
    refs = [c["reference"] for c in clips]
    s = score(refs, hyps)
    return {"wer": s.wer, "cer": s.cer, "sub": s.word_sub / s.words, "del": s.word_del / s.words,
            "ins": s.word_ins / s.words, "words": s.words,
            # Same rule as notebook 04: output more than twice as long as the reference.
            "looping": sum(len(h.split()) > 2 * len(r.split()) for r, h in zip(refs, hyps))}


def _lr_factor(step, warmup, total):
    if step < warmup:
        return (step + 1) / warmup
    return max(0.0, (total - step) / max(1, total - warmup))


LOG_EVERY = 10   # print a training line every this many optimizer steps (logging only)


def _clock(seconds):
    seconds = int(round(seconds))
    return f"{seconds // 3600}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def _gb(b):
    return b / 1e9


def _scores_line(s):
    return (f"strict WER {s['wer']:.2%} (substitutions {s['sub']:.1%}, deletions {s['del']:.1%}, "
            f"insertions {s['ins']:.1%}) | CER {s['cer']:.2%} | looping outputs {s['looping']}")


def steps_per_epoch(n_clips, batch_size, grad_accum):
    """Optimizer steps in one pass over n_clips; leftover micro-batches are dropped."""
    return math.ceil(n_clips / batch_size) // grad_accum


def train(config, train_clips, val_clips, out_dir):
    out_dir = Path(out_dir)
    train_clips = [c for c in train_clips if c["reference"]]
    val_clips = [c for c in val_clips if c["reference"]]
    if not train_clips or not val_clips:
        raise ValueError("training and validation clips with references are required")
    if len(train_clips) < config["batch_size"] * config["grad_accum"]:
        raise ValueError("fewer training clips than one optimizer step needs")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    records.set_seed(config["seed"])
    if device == "cuda":
        torch.cuda.reset_peak_memory_stats()
    start_time = time.time()

    processor = WhisperProcessor.from_pretrained(config["base_model"], revision=config["revision"])
    processor.tokenizer.set_prefix_tokens(language="arabic", task="transcribe", predict_timestamps=False)
    model = _load_base(config, device)
    model = get_peft_model(model, LoraConfig(
        r=config["rank"], lora_alpha=config["alpha"], lora_dropout=config["dropout"],
        target_modules=config["target_modules"], bias="none"))
    trainable = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(trainable, lr=config["learning_rate"])
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: _lr_factor(s, config["warmup_steps"], config["max_steps"]))

    stop_clips = early_stop_subset(val_clips, config["early_stop_fraction"], config["seed"])
    micro, accum = config["batch_size"], config["grad_accum"]
    per_epoch = steps_per_epoch(len(train_clips), micro, accum)
    n_trainable = sum(p.numel() for p in trainable)
    # bitsandbytes packs two 4-bit weights per byte, so a packed tensor's numel() is half its weights.
    n_total = sum(p.numel() * (2 if type(p).__name__ == "Params4bit" else 1) for p in model.parameters())
    train_hours = sum(float(c["duration"]) for c in train_clips) / 3600
    by_source = {}
    for c in train_clips:
        by_source[c["source"]] = by_source.get(c["source"], 0) + 1
    quant = ("QLoRA: frozen base in 4-bit NF4, double quantization, bf16 compute"
             if config["quantization"] == "4bit" else "LoRA: frozen base in full precision")
    gpu = (f"{torch.cuda.get_device_name(0)}, {_gb(torch.cuda.get_device_properties(0).total_memory):.1f} GB"
           if device == "cuda" else "CPU")
    bar = "=" * 100
    print(bar)
    print(f"Run          {config.get('name', out_dir.name)}")
    print(f"Model        {config['base_model']} | {quant}")
    print(f"Device       {gpu}")
    print(f"Adapter      rank {config['rank']}, alpha {config['alpha']} (scale {config['alpha'] / config['rank']:g}), "
          f"dropout {config['dropout']}, on {', '.join(config['target_modules'])}")
    print(f"Parameters   {n_trainable:,} trainable of {n_total:,} ({n_trainable / n_total:.2%})")
    print(f"Training     {len(train_clips)} clips, {train_hours:.2f} h | by source {by_source}")
    print(f"Validation   {len(val_clips)} clips from {len({c['speaker_id'] for c in val_clips})} programmes; "
          f"early stopping on a fixed {config['early_stop_fraction']:.0%} ({len(stop_clips)} clips), "
          f"final score on all {len(val_clips)}")
    print(f"Batch        {micro} clips x {accum} accumulation = {micro * accum} clips per optimizer step")
    print(f"Length       at most {config['max_steps']} steps = {config['max_steps'] / per_epoch:.1f} epochs "
          f"({per_epoch} steps per epoch)")
    print(f"Optimizer    AdamW, learning rate {config['learning_rate']:g}, {config['warmup_steps']} warmup steps, "
          f"then linear decay to 0 at step {config['max_steps']}; gradient clipping at 1.0")
    print(f"Early stop   evaluate every {config['eval_every']} steps; stop after {config['patience']} "
          f"evaluations without improvement | seed {config['seed']}")
    print(bar, flush=True)

    peaks = {"train": 0.0, "eval": 0.0}
    eval_seconds = [0.0]

    def evaluate(clips):
        # Training and decoding memory are recorded separately.
        if device == "cuda":
            peaks["train"] = max(peaks["train"], torch.cuda.max_memory_allocated())
            torch.cuda.reset_peak_memory_stats()
        t0 = time.time()
        s = _val_score(model, processor, clips, config["eval_batch_size"], device)
        s["seconds"] = round(time.time() - t0, 1)
        eval_seconds[0] += s["seconds"]
        if device == "cuda":
            peaks["eval"] = max(peaks["eval"], torch.cuda.max_memory_allocated())
            torch.cuda.reset_peak_memory_stats()
        return s

    print(f"Untrained model on the {len(stop_clips)} early-stopping clips ...", flush=True)
    s0 = evaluate(stop_clips)
    baseline = s0["wer"]
    print(f"  step 0: {_scores_line(s0)} | {s0['seconds']:.0f} s", flush=True)
    curve = [{"step": 0, "epoch": 0.0, "val_wer": baseline, "train_loss": None,
              **{k: s0[k] for k in ("cer", "sub", "del", "ins", "looping", "seconds")}}]
    train_log = []
    best_wer, best_step, bad, step, losses = math.inf, None, 0, 0, []
    rng = random.Random(config["seed"])
    stopped_early = False
    epoch = 0
    window = {"losses": [], "norms": [], "t": time.time(), "eval_at_start": eval_seconds[0]}
    header = (f"{'step':>11} | {'epoch':>6} | {'loss':>7} | {'lr':>8} | {'grad norm':>9} | "
              f"{'s/step':>6} | {'elapsed':>8} | {'ETA max':>8} | GPU now / peak")
    print("\nTraining (loss is the mean over the last steps; ETA assumes no early stop and excludes evaluations)")
    print(header, flush=True)
    model.train()

    while step < config["max_steps"] and not stopped_early:
        order = train_clips[:]
        rng.shuffle(order)
        batches = [order[i:i + micro] for i in range(0, len(order), micro)]
        for k in range(0, len(batches) - accum + 1, accum):
            for batch in batches[k:k + accum]:
                feats, labels = _encode(processor, batch, device)
                with torch.autocast("cuda", dtype=torch.bfloat16, enabled=device == "cuda"):
                    loss = model(input_features=feats, labels=labels).loss / accum
                loss.backward()
                losses.append(loss.item() * accum)
                window["losses"].append(loss.item() * accum)
            norm = float(torch.nn.utils.clip_grad_norm_(trainable, 1.0))
            lr = opt.param_groups[0]["lr"]
            opt.step()
            sched.step()
            opt.zero_grad()
            step += 1
            window["norms"].append(norm)
            ep = epoch + (k // accum + 1) / per_epoch
            if step % LOG_EVERY == 0 or step == 1 or step == config["max_steps"]:
                now = time.time()
                n_steps = len(window["norms"])
                train_time = now - window["t"] - (eval_seconds[0] - window["eval_at_start"])
                per_step = train_time / n_steps
                mean_loss = sum(window["losses"]) / len(window["losses"])
                mem = (f"{_gb(torch.cuda.memory_allocated()):.2f} / {_gb(torch.cuda.max_memory_allocated()):.2f} GB"
                       if device == "cuda" else "-")
                print(f"{step:>5}/{config['max_steps']:<5} | {ep:>6.2f} | {mean_loss:>7.4f} | {lr:>8.2e} | "
                      f"{sum(window['norms']) / n_steps:>9.3f} | {per_step:>6.2f} | {_clock(now - start_time):>8} | "
                      f"{_clock(per_step * (config['max_steps'] - step)):>8} | {mem}", flush=True)
                train_log.append({"step": step, "epoch": round(ep, 3), "loss": mean_loss, "lr": lr,
                                  "grad_norm": sum(window["norms"]) / n_steps, "seconds_per_step": per_step})
                window = {"losses": [], "norms": [], "t": now, "eval_at_start": eval_seconds[0]}
            if step % config["eval_every"] == 0 or step == config["max_steps"]:
                print(f"\n-- evaluation at step {step} (epoch {ep:.2f}) on {len(stop_clips)} early-stopping clips",
                      flush=True)
                s = evaluate(stop_clips)
                wer = s["wer"]
                curve.append({"step": step, "epoch": round(ep, 3), "val_wer": wer,
                              "train_loss": sum(losses) / len(losses),
                              **{k2: s[k2] for k2 in ("cer", "sub", "del", "ins", "looping", "seconds")}})
                print(f"   {_scores_line(s)} | {s['seconds']:.0f} s")
                print(f"   mean training loss since the last evaluation {sum(losses) / len(losses):.4f}")
                losses = []
                if wer < best_wer:
                    previous = (f"previous best {best_wer:.2%} at step {best_step}" if best_step
                                else f"untrained {baseline:.2%}")
                    best_wer, best_step, bad = wer, step, 0
                    model.save_pretrained(out_dir / "best")
                    print(f"   new best ({previous}); adapter saved to {out_dir / 'best'}\n", flush=True)
                else:
                    bad += 1
                    print(f"   no improvement on {best_wer:.2%} at step {best_step} "
                          f"({bad} of {config['patience']} allowed)\n", flush=True)
                    if bad >= config["patience"]:
                        stopped_early = True
                        break
                if step < config["max_steps"]:
                    print(header, flush=True)
            if step >= config["max_steps"]:
                break
        epoch += 1

    train_seconds = round(time.time() - start_time, 1)
    training_only = round(train_seconds - eval_seconds[0], 1)   # loading and optimizer steps, no decoding
    epochs_run = round(step / per_epoch, 2)
    best_epoch = round(best_step / per_epoch, 2) if best_step else None
    full, full_wer = None, None
    if best_step is not None:
        from peft import set_peft_model_state_dict
        from safetensors.torch import load_file
        print(f"Scoring the best adapter (step {best_step}) on all {len(val_clips)} validation clips ...", flush=True)
        set_peft_model_state_dict(model, load_file(str(out_dir / "best" / "adapter_model.safetensors")))
        full = evaluate(val_clips)
        full_wer = full["wer"]
    if device == "cuda":
        peaks["train"] = max(peaks["train"], torch.cuda.max_memory_allocated())
    gb = (lambda b: round(b / 1e9, 2)) if device == "cuda" else (lambda b: None)
    total = round(time.time() - start_time, 1)

    print("\n" + bar)
    print(f"Result       {config.get('name', out_dir.name)}")
    if stopped_early:
        print(f"Stopped      early at step {step} (epoch {epochs_run}): {config['patience']} evaluations "
              f"without improvement")
    else:
        print(f"Stopped      at the step limit, {step} steps (epoch {epochs_run})")
    if best_step is not None:
        print(f"Best         step {best_step} (epoch {best_epoch})")
        rel = (baseline - best_wer) / baseline
        change = f"{rel:.1%} relative reduction" if rel >= 0 else f"{-rel:.1%} relative increase"
        print(f"Early stop   strict WER untrained {baseline:.2%} -> best {best_wer:.2%} ({change})")
        print(f"Validation   all {len(val_clips)} clips, best adapter: {_scores_line(full)}")
    else:
        print("Best         none: no evaluation ran, so no adapter was saved")
    print(f"Time         {_clock(total)} in all: model loading and training {_clock(training_only)}, "
          f"validation decoding {_clock(eval_seconds[0])}")
    print(f"GPU memory   peak {gb(peaks['train'])} GB in training, {gb(peaks['eval'])} GB while decoding")
    print(bar, flush=True)

    return {"best_step": best_step, "best_epoch": best_epoch, "best_val_wer": best_wer, "full_val_wer": full_wer,
            "full_val": full, "baseline_val_wer": baseline, "early_stop_clips": len(stop_clips),
            "val_clips": len(val_clips), "train_clips": len(train_clips), "train_hours": round(train_hours, 3),
            "trainable_params": n_trainable, "total_params": n_total, "params_counted": "unpacked",
            "steps_per_epoch": per_epoch, "epochs_run": epochs_run,
            "curve": curve, "train_log": train_log, "steps_run": step, "stopped_early": stopped_early,
            "peak_gpu_gb": gb(peaks["train"]), "peak_eval_gpu_gb": gb(peaks["eval"]),
            "eval_seconds": round(eval_seconds[0], 1), "training_only_seconds": training_only,
            "train_seconds": train_seconds, "seconds": total}
