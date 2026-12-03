"""LoRA and QLoRA adaptation of Whisper on the diary training speakers.

Interface
- load_config(path): a LoRA configuration from configs/lora/, with defaults
  filled in.
- train(config, train_clips, val_clips, out_dir): one training run. Saves the
  adapter with the lowest validation strict WER to out_dir/best and returns
  the best step, its validation WER, the validation WER of the untrained base
  model, the training curve and peak GPU memory.

The config (base model, rank, target modules, learning rate, maximum steps,
seed, quantization and extra data sources) is a JSON file in configs/lora/.

- "quantization": null trains LoRA on full-precision base weights; "4bit"
  trains QLoRA: the frozen base model is loaded in 4-bit NF4 with double
  quantization and bf16 compute (Dettmers et al., 2023), and only the LoRA
  weights are trained. Needs the bitsandbytes package.
- "extra_sources": training-only data added to the natural-speech training
  speakers, from echo.corpus.EXTRA_SOURCES ("read", "tts"). Empty by default.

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

from echo import records
from echo.asr import generation_settings
from echo.audio import load
from echo.scoring import score

DEFAULTS = {
    "base_model": "openai/whisper-small",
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
}


def load_config(path):
    cfg = {**DEFAULTS, **json.loads(Path(path).read_text(encoding="utf-8"))}
    cfg["name"] = Path(path).stem
    if cfg["quantization"] not in (None, "4bit"):
        raise ValueError(f"unknown quantization {cfg['quantization']!r}")
    unknown = set(cfg["extra_sources"]) - {"read", "tts"}
    if unknown:
        raise ValueError(f"unknown extra sources {sorted(unknown)}")
    return cfg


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
            name, quantization_config=bnb, device_map={"": 0}, torch_dtype=torch.bfloat16)
        model.config.use_cache = False
        return prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    model = WhisperForConditionalGeneration.from_pretrained(name).to(device)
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
def _val_wer(model, processor, clips, batch_size, device):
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
    return score([c["reference"] for c in clips], hyps).wer


def _lr_factor(step, warmup, total):
    if step < warmup:
        return (step + 1) / warmup
    return max(0.0, (total - step) / max(1, total - warmup))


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

    processor = WhisperProcessor.from_pretrained(config["base_model"])
    processor.tokenizer.set_prefix_tokens(language="arabic", task="transcribe", predict_timestamps=False)
    model = _load_base(config, device)
    model = get_peft_model(model, LoraConfig(
        r=config["rank"], lora_alpha=config["alpha"], lora_dropout=config["dropout"],
        target_modules=config["target_modules"], bias="none"))
    trainable = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(trainable, lr=config["learning_rate"])
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: _lr_factor(s, config["warmup_steps"], config["max_steps"]))

    baseline = _val_wer(model, processor, val_clips, config["eval_batch_size"], device)
    curve = [{"step": 0, "val_wer": baseline, "train_loss": None}]
    best_wer, best_step, bad, step, losses = math.inf, None, 0, 0, []
    rng = random.Random(config["seed"])
    micro = config["batch_size"]
    stopped_early = False
    model.train()

    while step < config["max_steps"] and not stopped_early:
        order = train_clips[:]
        rng.shuffle(order)
        batches = [order[i:i + micro] for i in range(0, len(order), micro)]
        for k in range(0, len(batches) - config["grad_accum"] + 1, config["grad_accum"]):
            for batch in batches[k:k + config["grad_accum"]]:
                feats, labels = _encode(processor, batch, device)
                with torch.autocast("cuda", dtype=torch.bfloat16, enabled=device == "cuda"):
                    loss = model(input_features=feats, labels=labels).loss / config["grad_accum"]
                loss.backward()
                losses.append(loss.item() * config["grad_accum"])
            torch.nn.utils.clip_grad_norm_(trainable, 1.0)
            opt.step()
            sched.step()
            opt.zero_grad()
            step += 1
            if step % config["eval_every"] == 0 or step == config["max_steps"]:
                wer = _val_wer(model, processor, val_clips, config["eval_batch_size"], device)
                curve.append({"step": step, "val_wer": wer,
                              "train_loss": sum(losses) / len(losses)})
                losses = []
                print(f"step {step}: val strict WER {wer:.2%}", flush=True)
                if wer < best_wer:
                    best_wer, best_step, bad = wer, step, 0
                    model.save_pretrained(out_dir / "best")
                else:
                    bad += 1
                    if bad >= config["patience"]:
                        stopped_early = True
                        break
            if step >= config["max_steps"]:
                break

    peak = torch.cuda.max_memory_allocated() / 1e9 if device == "cuda" else None
    return {"best_step": best_step, "best_val_wer": best_wer, "baseline_val_wer": baseline,
            "curve": curve, "steps_run": step, "stopped_early": stopped_early,
            "peak_gpu_gb": round(peak, 2) if peak else None,
            "seconds": round(time.time() - start_time, 1)}
