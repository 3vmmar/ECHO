"""Import a public Egyptian Arabic dataset as training-only data.

Supported: MGB-3 from Hugging Face (MightyStudent/Egyptian-ASR-MGB-3), already
downloaded with its parquet files under ECHO_DATA/public/mgb3/hf/data.

Each segment becomes a 16 kHz mono clip ECHO_DATA/clips/M##/M##_####.wav,
where M## is its programme (M + programme number, for example M25 =
cooking_25; MGB-3 has no speaker labels). The partition comes from
configs/split_public.json (scripts/01b_make_public_split.py), so whole
programmes are in train, validation or test. The transcript is converted to the
ECHO spelling guide by echo.public.mgb3_text. A segment is registered with
status "excluded" and a reason when:
- its length is outside 1 to 30 seconds;
- its transcript is empty after conversion;
- more than 1% of its samples are clipped;
- its speaking rate, letters per second of detected speech, is outside
  MIN_RATE to MAX_RATE: the transcript then covers clearly less or more speech
  than the audio holds (a 30 s cut that does not match its text).

Every segment, kept or not, is listed with its measures in
ECHO_DATA/public/mgb3/import_report.csv.

Usage:
    python scripts/03f_import_public.py --dry-run   # measures and report only
    python scripts/03f_import_public.py             # write clips and manifests
"""

import argparse
import csv
import glob
import io
import json
import re
import statistics
import sys
from pathlib import Path

import librosa
import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo import paths  # noqa: E402
from echo.corpus import PUBLIC_MAX_S, PUBLIC_MIN_S  # noqa: E402
from echo.public import mgb3_text  # noqa: E402

VERSION = "mgb3-v1"
REVISION = "278ac692e8809883aa661d239ec58a4a5f97d535"
MIN_RATE, MAX_RATE = 7.0, 20.0     # letters per second of detected speech
MAX_CLIPPED = 0.01
SILENCE_TOP_DB = 35

ap = argparse.ArgumentParser()
ap.add_argument("--dry-run", action="store_true")
args = ap.parse_args()

root = paths.DATA_ROOT / "public" / "mgb3"
files = sorted(glob.glob(str(root / "hf" / "data" / "*.parquet")))
if not files:
    sys.exit(f"STOP: no parquet files in {root / 'hf' / 'data'}.")
manifest_path = paths.MANIFEST_DIR / "diary_manifest.csv"
transcripts_path = paths.MANIFEST_DIR / "transcripts.csv"
existing = list(csv.DictReader(open(manifest_path, encoding="utf-8"))) if manifest_path.exists() else []
if any(r["speaker_id"].startswith("M") for r in existing):
    sys.exit("STOP: MGB-3 is already registered. Nothing was changed.")
split_file = paths.CONFIG_DIR / "split_public.json"
public_split = (json.loads(split_file.read_text(encoding="utf-8")) if split_file.exists() else None)
if public_split is None and not args.dry_run:
    sys.exit("STOP: run scripts/01b_make_public_split.py first.")
partition_of = ({s: p for p in ("train", "val", "test") for s in public_split[p]} if public_split else {})

def programme_and_part(path):
    m = re.match(r"([A-Za-z]+)_(\d+)_first_12min_part_(\d+)\.wav$", path)
    if not m:
        sys.exit(f"STOP: unexpected MGB-3 file name {path}.")
    return f"M{int(m[2]):02d}", int(m[3])


segments = []
for f in files:
    for seg in pq.read_table(f).to_pylist():
        speaker, part = programme_and_part(seg["audio"]["path"])
        segments.append((speaker, part, Path(f).name, seg))
segments.sort(key=lambda x: (x[0], x[1]))

rows, report = [], []
counter = {}
for speaker, part, source_file, seg in segments:
    counter[speaker] = counter.get(speaker, 0) + 1
    clip_id = f"{speaker}_{counter[speaker]:04d}"
    audio, rate = sf.read(io.BytesIO(seg["audio"]["bytes"]), dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    if rate != 16000:
        audio = librosa.resample(audio, orig_sr=rate, target_sr=16000)
        rate = 16000
    duration = len(audio) / rate
    text = mgb3_text(seg["sentence"])
    clipped = float(np.mean(np.abs(audio) >= 0.99))
    speech = librosa.effects.split(audio, top_db=SILENCE_TOP_DB, frame_length=1024, hop_length=256)
    speech_s = sum(int(e - s) for s, e in speech) / rate
    letters = sum(c.isalpha() for c in text)
    speech_rate = letters / speech_s if speech_s > 0 else 0.0
    reason = ""
    if not PUBLIC_MIN_S <= duration <= PUBLIC_MAX_S:
        reason = "length"
    elif not text:
        reason = "no transcript"
    elif clipped > MAX_CLIPPED:
        reason = "clipped"
    elif not MIN_RATE <= speech_rate <= MAX_RATE:
        reason = "speaking rate: transcript does not match audio"
    report.append({"clip_id": clip_id, "source_file": source_file, "source_path": seg["audio"]["path"],
                   "duration": f"{duration:.3f}", "speech_s": f"{speech_s:.3f}",
                   "letters_per_speech_s": f"{speech_rate:.2f}", "clipped_fraction": f"{clipped:.4f}",
                   "status": "excluded" if reason else "ok", "reason": reason})
    rows.append((speaker, clip_id, audio, duration, text, reason, source_file, seg["audio"]["path"]))

rates = [float(r["letters_per_speech_s"]) for r in report]
kept = [r for r in report if r["status"] == "ok"]
print(f"{len(report)} segments, {sum(float(r['duration']) for r in report) / 3600:.2f} h")
print(f"speaking rate (letters per speech second): median {statistics.median(rates):.1f}, "
      f"5th {np.percentile(rates, 5):.1f}, 95th {np.percentile(rates, 95):.1f}")
for reason in sorted({r["reason"] for r in report if r["reason"]}):
    print(f"excluded, {reason}: {sum(r['reason'] == reason for r in report)}")
print(f"kept {len(kept)} segments, {sum(float(r['duration']) for r in kept) / 3600:.2f} h")

root.mkdir(parents=True, exist_ok=True)
with open(root / "import_report.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(report[0]))
    w.writeheader()
    w.writerows(report)
print(f"Report: {root / 'import_report.csv'}")
if args.dry_run:
    sys.exit(0)

missing = sorted({r[0] for r in rows} - set(partition_of))
if missing:
    sys.exit(f"STOP: programmes {missing} are not in {split_file}. Nothing was changed.")
for speaker in sorted({r[0] for r in rows}):
    clip_dir = paths.DATA_ROOT / "clips" / speaker
    if clip_dir.exists() and any(clip_dir.iterdir()):
        sys.exit(f"STOP: {clip_dir} is not empty. Nothing was changed.")
manifest_header = (paths.CONFIG_DIR / "manifest_header.csv").read_text(encoding="utf-8").strip().split(",")
transcripts_header = (paths.CONFIG_DIR / "transcripts_header.csv").read_text(encoding="utf-8").strip().split(",")
manifest, transcripts = [], []
for speaker, clip_id, audio, duration, text, reason, source_file, source_path in rows:
    wav_rel = f"clips/{speaker}/{clip_id}.wav"
    (paths.DATA_ROOT / "clips" / speaker).mkdir(parents=True, exist_ok=True)
    sf.write(paths.DATA_ROOT / wav_rel, audio, 16000, subtype="PCM_16")
    manifest.append({
        "speaker_id": speaker, "partition": partition_of[speaker], "clip_id": clip_id,
        "source_recording": f"MGB-3 HF {REVISION[:8]} {source_file} {source_path}",
        "start": "0", "end": f"{duration:.3f}", "duration": f"{duration:.3f}",
        "environment": "broadcast", "wav_path": wav_rel, "transcript_version": VERSION,
        "mixed_language": "1" if re.search("[A-Za-z]", text) else "0",
        "second_annotated": "0", "status": "excluded" if reason else "ok", "exclusion_reason": reason,
    })
    if text:
        transcripts.append({"clip_id": clip_id, "transcript_version": VERSION, "pass": "first",
                            "annotator": "MGB-3", "text": text})


def append(path, header, new_rows):
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=header)
        if new:
            w.writeheader()
        w.writerows(new_rows)


append(manifest_path, manifest_header, manifest)
append(transcripts_path, transcripts_header, transcripts)
for part in ("train", "val", "test"):
    done = [m for m in manifest if m["partition"] == part and m["status"] == "ok"]
    print(f"{part}: {len({m['speaker_id'] for m in done})} programmes, {len(done)} clips, "
          f"{sum(float(m['duration']) for m in done) / 3600:.2f} h")
