"""Transcribe one partition with one system under the fixed protocol.

Writes ECHO_DATA/predictions/<system>_<partition>[_<name>].json with the model
revision, protocol hash and software versions. Refuses to overwrite an
existing prediction file, and refuses the test partition until
configs/frozen.json exists (enforced by echo.corpus); systems added after the
freeze (configs/protocol_addendum.json) also need configs/frozen_addendum.json,
and of the B2 candidates only the selected one may run on test (enforced by
echo.addendum). Every run is logged to
logs/runs/runs.jsonl, including failures.

Clips are decoded in batches of 8 (Whisper Small) or 2 (Whisper Medium, whose
beam-search cache would not fit in 8 GB at 8). Every clip is padded to the
same 30 s window, so clips in a batch do not affect each other; the batch size
can only change floating-point rounding. It is stored in the prediction file.

Usage:
    python scripts/05_transcribe.py --system A --partition val
    python scripts/05_transcribe.py --system C --partition val --adapter <dir> --name r16
"""

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo import corpus, records  # noqa: E402
from echo.addendum import test_block_reason  # noqa: E402
from echo.asr import Recognizer  # noqa: E402
from echo.audio import load  # noqa: E402
from echo.paths import PREDICTIONS_DIR  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--system", required=True)
ap.add_argument("--partition", required=True, choices=corpus.ALL_PARTITIONS)
ap.add_argument("--adapter")
ap.add_argument("--name", default="")
ap.add_argument("--batch-size", type=int, help="default: 8 for Small, 2 for Medium")
args = ap.parse_args()

if args.partition == "test":
    blocked = test_block_reason(args.system)
    if blocked:
        sys.exit(f"STOP: {blocked}")

stem = f"{args.system}_{args.partition}" + (f"_{args.name}" if args.name else "")
out = PREDICTIONS_DIR / f"{stem}.json"
if out.exists():
    sys.exit(f"STOP: {out} already exists. Predictions are never overwritten.")

run = {"kind": "transcribe", "system": args.system, "partition": args.partition,
       "adapter": args.adapter, "output": str(out)}
start = time.time()
try:
    clips = corpus.diary_clips(args.partition)
    if not clips:
        raise RuntimeError(f"no clips with status ok in partition {args.partition}")
    rec = Recognizer(args.system, args.adapter)
    batch_size = args.batch_size or (2 if "medium" in rec.info["model"] else 8)
    predictions = {}
    for i in range(0, len(clips), batch_size):
        batch = clips[i:i + batch_size]
        texts = rec.transcribe([load(c["wav_path"]) for c in batch])
        predictions.update({c["clip_id"]: t for c, t in zip(batch, texts)})
        print(f"{min(i + batch_size, len(clips))}/{len(clips)}", end="\r")
    meta = {**rec.info, "partition": args.partition, "clips": len(clips), "batch_size": batch_size,
            "seconds": round(time.time() - start, 1), "environment": records.snapshot()}
    records.write_once(out, {"meta": meta, "predictions": predictions})
    records.log_run({**run, "status": "ok", "clips": len(clips), "seconds": meta["seconds"],
                     "revision": rec.info["revision"], "protocol_hash": rec.info["protocol_hash"]})
    print(f"\nWrote {len(predictions)} predictions to {out}")
except BaseException as e:
    records.log_run({**run, "status": "failed", "error": f"{type(e).__name__}: {e}",
                     "seconds": round(time.time() - start, 1)})
    raise
