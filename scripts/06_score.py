"""Score one prediction file against the references.

Reports strict WER (primary), relaxed WER (sensitivity check) and CER, pooled
and per speaker, using echo.scoring. References come from echo.corpus, so the
test partition stays locked until configs/frozen.json exists.

Usage:
    python scripts/06_score.py <prediction file> [--save]

--save writes results/tables/<prediction stem>_scores.json once and never
overwrites it. The table holds counts and rates only, no text.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo import corpus, records  # noqa: E402
from echo.paths import TABLES_DIR  # noqa: E402
from echo.scoring import SCORER_VERSION, Score, score  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("predictions")
ap.add_argument("--save", action="store_true")
args = ap.parse_args()

pred_file = Path(args.predictions)
data = json.loads(pred_file.read_text(encoding="utf-8"))
meta, preds = data["meta"], data["predictions"]
clips = corpus.diary_clips(meta["partition"])

missing = [c["clip_id"] for c in clips if c["clip_id"] not in preds]
no_ref = [c["clip_id"] for c in clips if not c["reference"]]
if missing or no_ref:
    sys.exit(f"STOP: {len(missing)} clip(s) without a prediction, {len(no_ref)} without a "
             f"reference. Fix the corpus or rerun transcription under a new name.")

by_speaker = {}
for c in clips:
    s = by_speaker.setdefault(c["speaker_id"], {"strict": Score(), "relaxed": Score()})
    s["strict"] += score(c["reference"], preds[c["clip_id"]])
    s["relaxed"] += score(c["reference"], preds[c["clip_id"]], relaxed=True)


def row(s):
    return {"words": s["strict"].words, "wer": round(s["strict"].wer, 4),
            "wer_relaxed": round(s["relaxed"].wer, 4), "cer": round(s["strict"].cer, 4)}


pooled = {"strict": sum((v["strict"] for v in by_speaker.values()), Score()),
          "relaxed": sum((v["relaxed"] for v in by_speaker.values()), Score())}
table = {"prediction_file": pred_file.name, "system": meta["system"],
         "partition": meta["partition"], "scorer_version": SCORER_VERSION,
         "pooled": row(pooled), "speakers": {k: row(v) for k, v in sorted(by_speaker.items())}}

print(f"System {meta['system']} on {meta['partition']} ({len(clips)} clips), scorer {SCORER_VERSION}")
print(f"{'speaker':<9}{'words':>7}{'WER':>9}{'WER rlx':>9}{'CER':>9}")
for name, r in [*table["speakers"].items(), ("pooled", table["pooled"])]:
    print(f"{name:<9}{r['words']:>7}{r['wer']:>9.2%}{r['wer_relaxed']:>9.2%}{r['cer']:>9.2%}")

if args.save:
    out = TABLES_DIR / f"{pred_file.stem}_scores.json"
    records.write_once(out, table)
    print(f"Saved {out}")
