"""Freeze the evaluation protocol before any test inference.

Writes configs/frozen.json with the scorer version, hashes of the protocol,
the speaker split, the scoring lists and the scorer source, the git commit and
the selected LoRA run(s) with their checkpoint hashes. Refuses to run if the
file already exists or the working tree has uncommitted changes. Once it
exists, echo.corpus unlocks the test partition and 09_final_evaluation.py
checks every hash against it.

Usage:
    python scripts/08_freeze_protocol.py --small s_r16_attn [--medium m_r16_attn]
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo import evaluation, paths, records  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--small", required=True, help="selected LoRA run for system C")
ap.add_argument("--medium", help="selected LoRA run for system C-M")
args = ap.parse_args()

frozen_file = paths.CONFIG_DIR / "frozen.json"
if frozen_file.exists():
    sys.exit(f"STOP: {frozen_file} already exists. The protocol is frozen.")
commit = records.snapshot()["git_commit"]
if commit is None or commit.endswith("-dirty"):
    sys.exit("STOP: commit all changes first, so the frozen state matches a git commit.")

selected = {}
for system, name in (("C", args.small), ("C-M", args.medium)):
    if not name:
        continue
    summary = json.loads((paths.RUNS_DIR / f"{name}.json").read_text(encoding="utf-8"))
    adapter = paths.CHECKPOINTS_DIR / name / "best"
    if not adapter.exists():
        sys.exit(f"STOP: no checkpoint at {adapter}")
    selected[system] = {"run": name, "adapter_dir": str(adapter),
                        "adapter_sha256": records.dir_hash(adapter),
                        "best_step": summary["best_step"], "best_val_wer": summary["best_val_wer"]}

frozen = {**evaluation.current_hashes(), "git_commit": commit, "selected": selected}
records.write_once(frozen_file, frozen)
records.log_run({"kind": "freeze", "status": "ok", "selected": selected})
print(json.dumps(frozen, indent=1))
print(f"Wrote {frozen_file}. Commit it; the test partition is now unlocked.")
