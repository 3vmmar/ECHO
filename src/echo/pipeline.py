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
  repeated under the same name.
- val_wer(run): the run's strict WER on all validation clips ("full_val_wer").
- selection(): per adapted system, the successful run with the lowest
  val_wer among runs whose base model and quantization match that system in
  configs/protocol.json.
- freeze(): 08_freeze_protocol.py with selection(), unless already frozen.
- final_test(): test predictions for every system that has what it needs
  (adapted systems need a frozen adapter), then 09_final_evaluation.py once.
"""

import json
import os
import subprocess
import sys

from echo import paths
from echo.asr import protocol


class StepFailed(RuntimeError):
    pass


def run_script(script, *args):
    cmd = [sys.executable, "-u", str(paths.REPO_ROOT / "scripts" / script), *map(str, args)]
    print("$ python scripts/" + " ".join([script, *map(str, args)]), flush=True)
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    proc = subprocess.Popen(cmd, cwd=paths.REPO_ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace", env=env, bufsize=1)
    for line in proc.stdout:
        print(line, end="", flush=True)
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
        print(f"{name}: already trained (best step {summary['best_step']}, "
              f"validation WER {val_wer(summary):.2%}); skipped.")
        return summary
    if (paths.CHECKPOINTS_DIR / name).exists():
        raise StepFailed(
            f"{name} has a checkpoint folder but no summary: an earlier run failed or was interrupted "
            f"(see logs/runs/runs.jsonl). To try again, delete {paths.CHECKPOINTS_DIR / name} "
            f"or copy configs/lora/{name}.json under a new name.")
    run_script("07_train_lora.py", name)
    return run_summary(name)


def val_wer(run):
    return run.get("full_val_wer", run["best_val_wer"])


def selection():
    runs = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(paths.RUNS_DIR.glob("*.json"))]
    runs = [r for r in runs if r.get("kind") == "lora" and r.get("best_step") is not None]
    picks = {}
    for system, spec in protocol()["systems"].items():
        if not spec["lora"]:
            continue
        cands = [r for r in runs if r["config"]["base_model"] == spec["model"]
                 and r["config"].get("quantization") == spec.get("quantization")]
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


def final_test():
    fr = frozen()
    if fr is None:
        raise StepFailed("Not frozen yet: run the freeze step in notebook 03 first.")
    for system, spec in protocol()["systems"].items():
        if spec["lora"]:
            if system not in fr["selected"]:
                print(f"{system}: no frozen adapter (not trained); left out.")
                continue
            transcribe(system, "test", adapter=fr["selected"][system]["adapter_dir"])
        else:
            transcribe(system, "test")
    out = paths.TABLES_DIR / "final_evaluation.json"
    if out.exists():
        print(f"{out.name} exists; the final evaluation runs once. Skipped.")
    else:
        run_script("09_final_evaluation.py")
    return json.loads(out.read_text(encoding="utf-8"))
