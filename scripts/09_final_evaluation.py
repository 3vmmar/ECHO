"""Final held-out evaluation.

Requires configs/frozen.json. Checks that the scorer, protocol, split and
scoring lists still match it, and that each test prediction file was made under
the frozen protocol (and, for C and C-M, with the frozen adapter). Then writes
pooled and per-speaker tables, paired speaker bootstrap intervals and the
success criteria to results/tables/final_evaluation.json, once.

Predictions are read from ECHO_DATA/predictions/<system>_test.json for A, B
and C, and A-M and C-M when present. Produce them first with
    python scripts/05_transcribe.py --system A --partition test
    python scripts/05_transcribe.py --system C --partition test --adapter <frozen adapter_dir>

Usage: python scripts/09_final_evaluation.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo import corpus, evaluation, paths, records  # noqa: E402
from echo.asr import protocol_hash  # noqa: E402

frozen_file = paths.CONFIG_DIR / "frozen.json"
if not frozen_file.exists():
    sys.exit("STOP: configs/frozen.json does not exist. Run 08_freeze_protocol.py first.")
frozen = json.loads(frozen_file.read_text(encoding="utf-8"))
mismatch = evaluation.frozen_mismatches()
if mismatch:
    sys.exit(f"STOP: these differ from configs/frozen.json: {mismatch}")
out = paths.TABLES_DIR / "final_evaluation.json"
if out.exists():
    sys.exit(f"STOP: {out} already exists. The final evaluation runs once.")

clips = corpus.diary_clips("test")
results, files = {}, {}
for system in ("A", "B", "C", "A-M", "C-M"):
    f = paths.PREDICTIONS_DIR / f"{system}_test.json"
    if not f.exists():
        if system in ("A", "B", "C"):
            sys.exit(f"STOP: missing {f}")
        continue
    data = json.loads(f.read_text(encoding="utf-8"))
    meta = data["meta"]
    if meta["protocol_hash"] != protocol_hash():
        sys.exit(f"STOP: {f.name} was made under a different protocol")
    if system in frozen["selected"]:
        if (meta.get("adapter") or {}).get("sha256") != frozen["selected"][system]["adapter_sha256"]:
            sys.exit(f"STOP: {f.name} was not made with the frozen adapter")
    elif system in ("C", "C-M"):
        sys.exit(f"STOP: no frozen adapter for {system}")
    missing = [c["clip_id"] for c in clips if c["clip_id"] not in data["predictions"]]
    if missing:
        sys.exit(f"STOP: {f.name} lacks {len(missing)} test clip(s)")
    results[system] = evaluation.clip_scores(clips, data["predictions"])
    files[system] = {"file": f.name, "revision": meta["revision"], "adapter": meta.get("adapter")}

comparisons = [("A", "C"), ("B", "C"), ("A", "B")]
if "A-M" in results and "C-M" in results:
    comparisons += [("A-M", "C-M"), ("C", "C-M")]
if "A-M" in results:
    comparisons += [("A", "A-M")]
report = {
    "frozen": frozen, "predictions": files, "tables": evaluation.tables(results),
    "bootstrap": [evaluation.bootstrap(results, a, b, relaxed=rel)
                  for a, b in comparisons for rel in (False, True)],
    "success": evaluation.success(results, "A", "C"),
}
if "A-M" in results and "C-M" in results:
    report["success_medium"] = evaluation.success(results, "A-M", "C-M")
records.write_once(out, report)
records.log_run({"kind": "final_evaluation", "status": "ok", "systems": list(results),
                 "all_met": report["success"]["all_met"]})

print(f"{'system':<6}{'words':>7}{'WER':>9}{'WER rlx':>9}{'CER':>9}")
for s, r in report["tables"]["pooled"].items():
    print(f"{s:<6}{r['words']:>7}{r['wer']:>9.2%}{r['wer_relaxed']:>9.2%}{r['cer']:>9.2%}")
for b in report["bootstrap"]:
    print(f"{b['base']} - {b['other']} ({b['scoring']}): {b['difference']:+.2%} "
          f"[{b['ci_low']:+.2%}, {b['ci_high']:+.2%}]")
for key in ("success", "success_medium"):
    if key in report:
        s = report[key]
        print(f"{s['adapted']} vs {s['base']}: " + ", ".join(
            f"{k} {'met' if v['met'] else 'not met'}" for k, v in s["criteria"].items()))
print(f"Saved {out}")
