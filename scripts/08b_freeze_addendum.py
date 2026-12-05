"""Freeze the systems added after the main freeze, before any of their test runs.

Writes configs/frozen_addendum.json with: hashes of configs/protocol_addendum.json
and configs/frozen.json, the git commit, B2 (the candidate with the lowest
validation strict WER, checked here from the validation predictions of every
candidate) and the selected LoRA and QLoRA run for each added adapted system
(C-T, C-TQ), with checkpoint hashes. Each run must match its system's base
model, revision and quantization.

Refuses to run if configs/frozen.json is missing or no longer matches the
files it froze, if configs/frozen_addendum.json exists, or if the code is not
committed.

Usage:
    python scripts/08b_freeze_addendum.py --b2 B2-cs --select C-T=t_r16_attn --select C-TQ=t_q16_attn
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo import addendum, evaluation, paths, records  # noqa: E402
from echo.asr import addendum as load_addendum, addendum_hash  # noqa: E402
from echo.lora import load_config  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--b2", required=True, help="the B2 candidate with the lowest validation WER")
ap.add_argument("--select", action="append", default=[], metavar="SYSTEM=RUN",
                help="the run chosen on validation for an added adapted system")
args = ap.parse_args()

if not (paths.CONFIG_DIR / "frozen.json").exists():
    sys.exit("STOP: configs/frozen.json does not exist; the main protocol must be frozen first.")
mismatch = evaluation.frozen_mismatches()
if mismatch:
    sys.exit(f"STOP: these differ from configs/frozen.json: {mismatch}")
if addendum.FROZEN_FILE.exists():
    sys.exit(f"STOP: {addendum.FROZEN_FILE} already exists. The addendum is frozen.")
commit = records.snapshot()["git_commit"]
if commit is None or commit.endswith("-dirty"):
    sys.exit("STOP: commit the code first, so the frozen state matches a git commit.")

add = load_addendum()
systems = add["systems"]
candidates = add["b2_candidates"]
missing = [s for s in candidates if not (paths.PREDICTIONS_DIR / f"{s}_val.json").exists()]
if missing:
    sys.exit(f"STOP: no validation predictions for B2 candidates {missing}")
wers = {s: addendum.val_wer(s) for s in candidates}
best = addendum.b2_choice(wers)
if args.b2 != best:
    sys.exit(f"STOP: {args.b2} is not the candidate with the lowest validation WER ({best}): {wers}")
b2 = {"system": best, "model": systems[best]["model"], "revision": systems[best]["revision"],
      "val_wer": wers[best], "candidates_val_wer": wers}

selected = {}
for system, name in (item.split("=", 1) for item in args.select):
    spec = systems.get(system)
    if spec is None or not spec["lora"]:
        sys.exit(f"STOP: {system} is not an added adapted system in configs/protocol_addendum.json")
    config = load_config(paths.LORA_CONFIG_DIR / f"{name}.json")
    if ((config["base_model"], config["quantization"], config["revision"])
            != (spec["model"], spec.get("quantization"), spec.get("revision"))):
        sys.exit(f"STOP: run {name} does not match system {system}")
    summary = json.loads((paths.RUNS_DIR / f"{name}.json").read_text(encoding="utf-8"))
    adapter = paths.CHECKPOINTS_DIR / name / "best"
    if not adapter.exists():
        sys.exit(f"STOP: no checkpoint at {adapter}")
    selected[system] = {"run": name, "adapter_dir": str(adapter), "adapter_sha256": records.dir_hash(adapter),
                        "best_step": summary["best_step"], "best_val_wer": summary["best_val_wer"],
                        "full_val_wer": summary.get("full_val_wer")}

frozen = {"addendum_sha256": addendum_hash(),
          "frozen_sha256": records.file_hash(paths.CONFIG_DIR / "frozen.json"),
          "git_commit": commit, "b2": b2, "selected": selected}
records.write_once(addendum.FROZEN_FILE, frozen)
records.log_run({"kind": "freeze_addendum", "status": "ok", "b2": best, "selected": selected})
print(json.dumps(frozen, indent=1))
print(f"Wrote {addendum.FROZEN_FILE}. Commit it; the added systems may now run on test.")
