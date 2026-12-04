"""Freeze the evaluation protocol before any test inference.

Writes configs/frozen.json with the scorer version, hashes of the protocol,
the speaker split, the scoring lists and the scorer source, the git commit and
the selected LoRA or QLoRA run for each adapted system, with checkpoint
hashes. Each selected run must use the base model and quantization that
configs/protocol.json gives the system, and system C is required. Refuses to run if the
file already exists or the working tree has uncommitted changes. Once it
exists, echo.corpus unlocks the test partition and 09_final_evaluation.py
checks every hash against it.

Usage:
    python scripts/08_freeze_protocol.py --select C=s_r16_attn
        [--select C-Q=s_q16_attn --select C-M=m_r16_attn ...]
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo import evaluation, paths, records  # noqa: E402
from echo.asr import protocol  # noqa: E402
from echo.lora import load_config  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--select", action="append", required=True, metavar="SYSTEM=RUN",
                help="the run chosen on validation for an adapted system")
args = ap.parse_args()
systems = protocol()["systems"]
choices = dict(item.split("=", 1) for item in args.select)
if "C" not in choices:
    sys.exit("STOP: system C needs a selected run (--select C=<run>).")

frozen_file = paths.CONFIG_DIR / "frozen.json"
if frozen_file.exists():
    sys.exit(f"STOP: {frozen_file} already exists. The protocol is frozen.")
commit = records.snapshot()["git_commit"]
if commit is None or commit.endswith("-dirty"):
    sys.exit("STOP: commit all changes first, so the frozen state matches a git commit.")

selected = {}
for system, name in choices.items():
    spec = systems.get(system)
    if spec is None or not spec["lora"]:
        sys.exit(f"STOP: {system} is not an adapted system in configs/protocol.json")
    config = load_config(paths.LORA_CONFIG_DIR / f"{name}.json")
    if (config["base_model"], config["quantization"]) != (spec["model"], spec.get("quantization")):
        sys.exit(f"STOP: run {name} ({config['base_model']}, {config['quantization']}) does not "
                 f"match system {system} ({spec['model']}, {spec.get('quantization')})")
    summary = json.loads((paths.RUNS_DIR / f"{name}.json").read_text(encoding="utf-8"))
    adapter = paths.CHECKPOINTS_DIR / name / "best"
    if not adapter.exists():
        sys.exit(f"STOP: no checkpoint at {adapter}")
    selected[system] = {"run": name, "adapter_dir": str(adapter),
                        "adapter_sha256": records.dir_hash(adapter),
                        "best_step": summary["best_step"], "best_val_wer": summary["best_val_wer"],
                        "full_val_wer": summary.get("full_val_wer")}

frozen = {**evaluation.current_hashes(), "git_commit": commit, "selected": selected}
records.write_once(frozen_file, frozen)
records.log_run({"kind": "freeze", "status": "ok", "selected": selected})
print(json.dumps(frozen, indent=1))
print(f"Wrote {frozen_file}. Commit it; the test partition is now unlocked.")
