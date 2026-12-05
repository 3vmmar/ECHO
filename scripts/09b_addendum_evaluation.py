"""Held-out evaluation of the systems added after the freeze, once.

Requires configs/frozen.json (unchanged) and configs/frozen_addendum.json.
Scores every frozen system's existing test predictions (nothing frozen is
re-run) together with B2 (the selected candidate, reported as "B2"), A-T, C-T
and C-TQ. Each added system's prediction file must carry the addendum hash and
pinned revision, and adapted systems the frozen adapter. Writes pooled and
per-programme tables, paired programme bootstrap intervals for the
comparisons in configs/protocol_addendum.json, and the success criteria for
its "success_pairs", to results/tables/addendum_evaluation.json, once. The
main results in results/tables/final_evaluation.json are not changed.

Usage: python scripts/09b_addendum_evaluation.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo import addendum, corpus, evaluation, paths, records  # noqa: E402
from echo.asr import addendum as load_addendum, addendum_hash, protocol, protocol_hash  # noqa: E402

frozen = json.loads((paths.CONFIG_DIR / "frozen.json").read_text(encoding="utf-8"))
mismatch = evaluation.frozen_mismatches()
if mismatch:
    sys.exit(f"STOP: these differ from configs/frozen.json: {mismatch}")
fa = addendum.frozen()
if fa is None:
    sys.exit("STOP: configs/frozen_addendum.json does not exist. Run 08b_freeze_addendum.py first.")
if fa["addendum_sha256"] != addendum_hash():
    sys.exit("STOP: configs/protocol_addendum.json changed after the addendum freeze.")
if fa["frozen_sha256"] != records.file_hash(paths.CONFIG_DIR / "frozen.json"):
    sys.exit("STOP: configs/frozen.json changed after the addendum freeze.")
out = paths.TABLES_DIR / "addendum_evaluation.json"
if out.exists():
    sys.exit(f"STOP: {out} already exists. The addendum evaluation runs once.")

p, add = protocol(), load_addendum()
clips = corpus.diary_clips("test")
results, files = {}, {}


def load(system, label, adapter_sha=None, revision=None, added=False):
    f = paths.PREDICTIONS_DIR / f"{system}_test.json"
    if not f.exists():
        sys.exit(f"STOP: missing {f}")
    data = json.loads(f.read_text(encoding="utf-8"))
    meta = data["meta"]
    if meta["protocol_hash"] != protocol_hash():
        sys.exit(f"STOP: {f.name} was made under a different protocol")
    if added and meta.get("addendum_hash") != addendum_hash():
        sys.exit(f"STOP: {f.name} was made under a different addendum")
    if revision and meta["revision"] != revision:
        sys.exit(f"STOP: {f.name} was made with revision {meta['revision']}, not the pinned {revision}")
    if adapter_sha and (meta.get("adapter") or {}).get("sha256") != adapter_sha:
        sys.exit(f"STOP: {f.name} was not made with the frozen adapter")
    missing = [c["clip_id"] for c in clips if c["clip_id"] not in data["predictions"]]
    if missing:
        sys.exit(f"STOP: {f.name} lacks {len(missing)} test clip(s)")
    results[label] = evaluation.clip_scores(clips, data["predictions"])
    files[label] = {"file": f.name, "model": meta["model"], "revision": meta["revision"],
                    "adapter": meta.get("adapter"), "quantization": meta.get("quantization")}


for system, spec in p["systems"].items():
    if (paths.PREDICTIONS_DIR / f"{system}_test.json").exists():
        sel = frozen["selected"].get(system)
        load(system, system, adapter_sha=sel["adapter_sha256"] if sel else None)
b2 = fa["b2"]
load(b2["system"], "B2", revision=b2["revision"], added=True)
for system, spec in add["systems"].items():
    if spec.get("role") == "B2 candidate":
        continue
    if spec["lora"] and system not in fa["selected"]:
        print(f"{system}: no frozen adapter; left out.")
        continue
    sel = fa["selected"].get(system)
    load(system, system, adapter_sha=sel["adapter_sha256"] if sel else None, revision=spec.get("revision"),
         added=True)

comparisons = [(a, b) for a, b in add["comparisons"] if a in results and b in results]
report = {
    "frozen": frozen, "frozen_addendum": fa, "predictions": files, "tables": evaluation.tables(results),
    "bootstrap": [evaluation.bootstrap(results, a, b, relaxed=rel) for a, b in comparisons for rel in (False, True)],
    "success": [evaluation.success(results, a, b) for a, b in add["success_pairs"] if a in results and b in results],
}
records.write_once(out, report)
records.log_run({"kind": "addendum_evaluation", "status": "ok", "systems": list(results), "b2": b2["system"]})

print(f"{'system':<6}{'words':>7}{'WER':>9}{'WER rlx':>9}{'CER':>9}")
for s, r in report["tables"]["pooled"].items():
    print(f"{s:<6}{r['words']:>7}{r['wer']:>9.2%}{r['wer_relaxed']:>9.2%}{r['cer']:>9.2%}")
for b in report["bootstrap"]:
    print(f"{b['base']} - {b['other']} ({b['scoring']}): {b['difference']:+.2%} "
          f"[{b['ci_low']:+.2%}, {b['ci_high']:+.2%}]")
for s in report["success"]:
    print(f"{s['adapted']} vs {s['base']}: " + ", ".join(
        f"{k} {'met' if v['met'] else 'not met'}" for k, v in s["criteria"].items()))
print(f"B2 = {b2['system']} ({b2['model']}). Saved {out}")
