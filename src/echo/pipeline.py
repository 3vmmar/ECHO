"""Run the ECHO pipeline from the notebooks, one safe step at a time.

Each step calls the matching script in scripts/ in a separate Python process
(so GPU memory is released after every step), streams its output into the
notebook, and raises if it fails. Every step can be re-run: a step whose
output already exists is skipped, so "Run all" resumes where it stopped and
never overwrites predictions, runs, the freeze or the final evaluation.

Interface
- run_script(script, *args): run scripts/<script>; raises StepFailed on a
  non-zero exit.
- prediction_file(system, partition, name=""): ECHO_DATA/predictions path.
- transcribe(system, partition, adapter=None, name=""): 05_transcribe.py
  unless the prediction file exists.
- run_summary(name): logs/runs/<name>.json as a dict, or None.
- train(name): 07_train_lora.py unless the run has a summary. A run that left
  a checkpoint folder but no summary failed or was interrupted: it is logged
  in logs/runs/runs.jsonl and this raises, because runs are never silently
  repeated under the same name. Interrupting the notebook stops the training
  process too and logs the run as interrupted.
- steps_per_epoch(summary): optimizer steps per pass over the training data.
- report(summary): a readable account of a finished run (settings, epochs,
  stopping point, scores, cost and the validation curve).
- val_wer(run): the run's strict WER on all validation clips ("full_val_wer").
- selection(): lowest full validation WER per adapted system among the
  ten original runs. The addendum separately considers rounds 1 and 2.
- round3(): configs/protocol_round3.json as a dict, or None.
- freeze(): 08_freeze_protocol.py with selection(), unless already frozen.
- addendum_selection(), freeze_addendum(), addendum_test(): the same three
  steps for the systems added after the freeze (B2 and Whisper Large-v3
  Turbo, configs/protocol_addendum.json), with their own freeze in
  configs/frozen_addendum.json and evaluation in
  results/tables/addendum_evaluation.json.
- final_test(): test predictions for every system that has what it needs
  (adapted systems need a frozen adapter), then 09_final_evaluation.py once.
"""

import json
import math
import os
import subprocess
import sys

from echo import addendum as addendum_module
from echo import evaluation, paths, records
from echo.asr import addendum, addendum_hash, protocol


# Original notebook 03 order, declared before training. Later configurations
# share model families with these runs and must never enter this selection.
ROUND1_RUNS = (
    "s_r16_attn", "s_q16_attn", "m_r16_attn", "m_q16_attn",
    "s_r8_attn", "s_r32_attn", "s_r16_all", "s_q16_all",
    "s_r16_attn_lr1e-4", "s_r16_attn_read",
)


class StepFailed(RuntimeError):
    pass


def run_script(script, *args):
    cmd = [sys.executable, "-u", str(paths.REPO_ROOT / "scripts" / script), *map(str, args)]
    print("$ python scripts/" + " ".join([script, *map(str, args)]), flush=True)
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    proc = subprocess.Popen(cmd, cwd=paths.REPO_ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace", env=env, bufsize=1)
    try:
        for line in proc.stdout:
            print(line, end="", flush=True)
    except KeyboardInterrupt:
        # Interrupting the notebook does not reach the child process on Windows:
        # stop it, so it does not keep the GPU busy in the background.
        proc.kill()
        proc.wait()
        raise
    if proc.wait() != 0:
        raise StepFailed(f"scripts/{script} failed with exit code {proc.returncode}; see the output above.")


def prediction_file(system, partition, name=""):
    return paths.PREDICTIONS_DIR / (f"{system}_{partition}" + (f"_{name}" if name else "") + ".json")


def transcribe(system, partition, adapter=None, name=""):
    out = prediction_file(system, partition, name)
    if out.exists():
        print(f"{out.name} exists; skipped.")
        return out
    args = ["--system", system, "--partition", partition]
    if adapter:
        args += ["--adapter", adapter]
    if name:
        args += ["--name", name]
    run_script("05_transcribe.py", *args)
    return out


def run_summary(name):
    f = paths.RUNS_DIR / f"{name}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def train(name):
    summary = run_summary(name)
    if summary is not None:
        print(f"{name}: already trained; skipped. Its saved results:")
        print(report(summary))
        return summary
    if (paths.CHECKPOINTS_DIR / name).exists():
        raise StepFailed(
            f"{name} has a checkpoint folder but no summary: an earlier run failed or was interrupted "
            f"(see logs/runs/runs.jsonl). To try again, delete {paths.CHECKPOINTS_DIR / name} "
            f"or copy configs/lora/{name}.json under a new name.")
    try:
        run_script("07_train_lora.py", name)
    except KeyboardInterrupt:
        records.log_run({"kind": "lora", "name": name, "status": "interrupted",
                         "error": "stopped from the notebook before the run finished"})
        print(f"\n{name} interrupted and logged in logs/runs/runs.jsonl.")
        raise
    return run_summary(name)


def _pct(x):
    return "-" if x is None else f"{x:.2%}"


def steps_per_epoch(s):
    """Optimizer steps per pass over the training clips of a run summary."""
    if s.get("steps_per_epoch"):
        return s["steps_per_epoch"]
    c = s["config"]
    n = sum(s.get("training_clips_by_source", {}).values())
    return math.ceil(n / c["batch_size"]) // c["grad_accum"] if n else None


def report(s):
    """A readable account of a finished run from its summary (older summaries lack some fields)."""
    c = s["config"]
    n_train = s.get("train_clips") or sum(s.get("training_clips_by_source", {}).values())
    per_epoch = steps_per_epoch(s)
    ep = (lambda step: f"{step / per_epoch:.2f}" if per_epoch and step is not None else "-")
    lines = [
        f"  model        {c['base_model']} | {'QLoRA 4-bit NF4' if c.get('quantization') else 'LoRA'} | "
        f"rank {c['rank']}, alpha {c['alpha']}, dropout {c['dropout']}, on {', '.join(c['target_modules'])}",
        f"  training     {n_train} clips {s.get('training_clips_by_source', '')} | batch {c['batch_size']} x "
        f"{c['grad_accum']} = {c['batch_size'] * c['grad_accum']} | {per_epoch} steps per epoch | "
        f"lr {c['learning_rate']:g}, warmup {c['warmup_steps']}, max {c['max_steps']} steps",
    ]
    if s.get("trainable_params"):
        if c.get("quantization") and s.get("params_counted") != "unpacked":
            # Runs before this fix counted each packed 4-bit tensor as half its weights.
            lines.append(f"  parameters   {s['trainable_params']:,} trainable (total not comparable: "
                         f"4-bit weights were counted packed)")
        else:
            lines.append(f"  parameters   {s['trainable_params']:,} trainable of {s['total_params']:,} "
                         f"({s['trainable_params'] / s['total_params']:.2%})")
    stop = (f"early at step {s['steps_run']} (epoch {ep(s['steps_run'])})" if s.get("stopped_early")
            else f"at step {s.get('steps_run')} (epoch {ep(s.get('steps_run'))})")
    lines += [
        f"  stopped      {stop}; best step {s['best_step']} (epoch {ep(s['best_step'])})",
        f"  early stop   untrained {_pct(s['baseline_val_wer'])} -> best {_pct(s['best_val_wer'])} "
        f"on {s.get('early_stop_clips')} clips",
        f"  validation   strict WER {_pct(s.get('full_val_wer'))} on all {s.get('val_clips')} clips"
        + (f" | CER {_pct(s['full_val']['cer'])} | outputs >2x reference length {s['full_val']['looping']}" if s.get("full_val") else ""),
        f"  cost         {s['seconds'] / 60:.1f} min total | peak GPU {s.get('peak_gpu_gb')} GB training, "
        f"{s.get('peak_eval_gpu_gb')} GB decoding",
        "  curve        step  epoch  train loss  early-stop WER",
    ]
    for r in s["curve"]:
        loss = "-" if r.get("train_loss") is None else f"{r['train_loss']:.4f}"
        mark = "  <- best" if r["step"] == s["best_step"] else ""
        lines.append(f"               {r['step']:>4}  {ep(r['step']):>5}  {loss:>10}  {r['val_wer']:>13.2%}{mark}")
    return "\n".join(lines)


def val_wer(run):
    return run.get("full_val_wer")


def round3():
    f = paths.CONFIG_DIR / "protocol_round3.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def selection(systems=None, *, run_names=ROUND1_RUNS):
    """Match model, quantization and pinned revision within the declared search space."""
    runs = [r for name in sorted(run_names) if (r := run_summary(name))
            and r.get("kind") == "lora" and r["name"] == name and r.get("best_step") is not None
            and val_wer(r) is not None and math.isfinite(val_wer(r))]
    picks = {}
    for system, spec in (protocol()["systems"] if systems is None else systems).items():
        if not spec["lora"]:
            continue
        cands = [r for r in runs if r["config"]["base_model"] == spec["model"]
                 and r["config"].get("quantization") == spec.get("quantization")
                 and (spec.get("revision") is None or r["config"].get("revision") == spec["revision"])]
        if cands:
            picks[system] = min(cands, key=val_wer)
    return picks


def frozen():
    f = paths.CONFIG_DIR / "frozen.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def freeze():
    if frozen() is not None:
        print("Already frozen; skipped.")
        return frozen()
    picks = selection()
    if "C" not in picks:
        raise StepFailed("System C has no successful run yet: train at least one Whisper Small LoRA run.")
    args = []
    for system, run in picks.items():
        args += ["--select", f"{system}={run['name']}"]
    run_script("08_freeze_protocol.py", *args)
    return frozen()


def _checked_freeze():
    fr = frozen()
    if fr is None:
        raise StepFailed("Not frozen yet: run the freeze step in notebook 03 first.")
    mismatch = evaluation.frozen_mismatches()
    if mismatch:
        raise StepFailed(f"Changed since the main freeze: {mismatch}")
    return fr


def _saved_report(out, fr, fa=None):
    report = json.loads(out.read_text(encoding="utf-8"))
    if report.get("frozen") != fr or report.get("frozen_addendum") != fa:
        raise StepFailed(f"{out.name} does not match the current freeze.")
    print(f"Using {out.name}. Skipping test inference and evaluation.")
    return report


def final_test():
    fr = _checked_freeze()
    out = paths.TABLES_DIR / "final_evaluation.json"
    if out.exists():
        return _saved_report(out, fr)
    for system, spec in protocol()["systems"].items():
        if spec["lora"]:
            if system not in fr["selected"]:
                print(f"{system}: no frozen adapter (not trained); left out.")
                continue
            transcribe(system, "test", adapter=fr["selected"][system]["adapter_dir"])
        else:
            transcribe(system, "test")
    run_script("09_final_evaluation.py")
    return json.loads(out.read_text(encoding="utf-8"))


# ---- Systems added after the freeze (configs/protocol_addendum.json) ----

def addendum_selection():
    """B2 (lowest validation WER among the candidates with validation predictions) and the
    selected run for each added adapted system."""
    add = addendum()
    picks = selection(add["systems"], run_names=(*ROUND1_RUNS, *add["search_space"]))
    have = [s for s in add["b2_candidates"] if prediction_file(s, "val").exists()]
    wers = {s: addendum_module.val_wer(s) for s in have}
    return {"b2": addendum_module.b2_choice(wers) if wers else None, "b2_val_wer": wers, "runs": picks}


def freeze_addendum():
    if addendum_module.frozen() is not None:
        print("Addendum already frozen; skipped.")
        return addendum_module.frozen()
    add = addendum()
    sel = addendum_selection()
    missing = [s for s in add["b2_candidates"] if s not in sel["b2_val_wer"]]
    if missing:
        raise StepFailed(f"B2 candidates without validation predictions: {missing}")
    args = ["--b2", sel["b2"]]
    for system, run in sel["runs"].items():
        args += ["--select", f"{system}={run['name']}"]
    run_script("08b_freeze_addendum.py", *args)
    return addendum_module.frozen()


def addendum_test():
    fr = _checked_freeze()
    fa = addendum_module.frozen()
    if fa is None:
        raise StepFailed("The addendum is not frozen yet: run the addendum freeze step first.")
    if (fa["addendum_sha256"] != addendum_hash()
            or fa["frozen_sha256"] != records.file_hash(paths.CONFIG_DIR / "frozen.json")):
        raise StepFailed("The addendum protocol or main freeze changed after the addendum freeze.")
    out = paths.TABLES_DIR / "addendum_evaluation.json"
    if out.exists():
        return _saved_report(out, fr, fa)
    transcribe(fa["b2"]["system"], "test")
    for system, spec in addendum()["systems"].items():
        if spec.get("role") == "B2 candidate":
            continue
        if spec["lora"]:
            if system not in fa["selected"]:
                print(f"{system}: no frozen adapter (not trained); left out.")
                continue
            transcribe(system, "test", adapter=fa["selected"][system]["adapter_dir"])
        else:
            transcribe(system, "test")
    run_script("09b_addendum_evaluation.py")
    return json.loads(out.read_text(encoding="utf-8"))
