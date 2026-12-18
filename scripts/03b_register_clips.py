"""Register a transcribed recording in the diary manifest and transcripts.

Takes a clip folder made by 03_convert_audio.py whose transcription sheet is
filled in, copies the clips to ECHO_DATA/clips/<speaker>/<speaker>_NNNN.wav and
appends one row per clip to manifests/diary_manifest.csv and one first-pass row
to manifests/transcripts.csv. The partition comes from configs/split.json, is
"pilot" for pilot IDs (P01, P02, ...) and "train" for read-speech (R01, ...),
free-speech (F01, ...) and TTS (T01, ...) IDs. These never get a corpus ID.

Clips whose text is empty are registered as excluded with the reason in the
sheet's notes column (or "no transcript"). Stops without changing anything if
the recording is already registered.

Usage:
    python scripts/03b_register_clips.py <clip folder> <speaker id> --annotator YM
        [--environment home] [--version v1]

Example: python scripts/03b_register_clips.py C:/ECHO_DATA/clips/D1 P01 --annotator AA
"""

import argparse
import csv
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo import corpus, paths  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("folder")
ap.add_argument("speaker")
ap.add_argument("--annotator", required=True)
ap.add_argument("--environment", default="unspecified")
ap.add_argument("--version", default="v1")
args = ap.parse_args()

folder, speaker = Path(args.folder), args.speaker
prefix = folder.name
if re.fullmatch(r"P\d\d", speaker):
    partition = "pilot"
elif re.fullmatch(r"[RFT]\d\d", speaker):
    partition = "train"
else:
    partition = corpus.split().get(speaker)
    if partition is None:
        sys.exit(f"STOP: {speaker} is not in configs/split.json and is not a pilot "
                 f"(P01, ...), read-speech (R01, ...), free-speech (F01, ...) or TTS (T01, ...) ID.")

segments = list(csv.DictReader(open(folder / f"{prefix}_segments.csv", encoding="utf-8")))
sheet = {r["clip_id"]: r for r in csv.DictReader(open(folder / f"{prefix}_transcription_sheet.csv",
                                                      encoding="utf-8-sig"))}
manifest_path = paths.MANIFEST_DIR / "diary_manifest.csv"
transcripts_path = paths.MANIFEST_DIR / "transcripts.csv"


def read_rows(path):
    return list(csv.DictReader(open(path, encoding="utf-8"))) if path.exists() else []


existing = read_rows(manifest_path)
source = segments[0]["source_recording"]
if any(r["speaker_id"] == speaker and r["source_recording"] == source for r in existing):
    sys.exit(f"STOP: {source} is already registered for {speaker}.")
taken = [int(r["clip_id"].split("_")[1]) for r in existing if r["speaker_id"] == speaker]
next_index = max(taken, default=0) + 1

manifest_header = (paths.CONFIG_DIR / "manifest_header.csv").read_text(encoding="utf-8").strip().split(",")
transcripts_header = (paths.CONFIG_DIR / "transcripts_header.csv").read_text(encoding="utf-8").strip().split(",")

new_manifest, new_transcripts, copies = [], [], []
for i, seg in enumerate(segments):
    old_id = seg["clip_id"]
    clip_id = f"{speaker}_{next_index + i:04d}"
    text = sheet[old_id]["text"].strip()
    note = sheet[old_id].get("notes", "").strip()
    wav_rel = f"clips/{speaker}/{clip_id}.wav"
    copies.append((folder / f"{old_id}.wav", paths.DATA_ROOT / wav_rel))
    new_manifest.append({
        "speaker_id": speaker, "partition": partition, "clip_id": clip_id,
        "source_recording": seg["source_recording"], "start": seg["start"], "end": seg["end"],
        "duration": seg["duration"], "environment": args.environment, "wav_path": wav_rel,
        "transcript_version": args.version,
        "mixed_language": "1" if re.search("[A-Za-z]", text) else "0",
        "second_annotated": "0", "status": "ok" if text else "excluded",
        "exclusion_reason": "" if text else (note or "no transcript"),
    })
    if text:
        new_transcripts.append({"clip_id": clip_id, "transcript_version": args.version,
                                "pass": "first", "annotator": args.annotator, "text": text})

for src, dst in copies:
    if dst.exists():
        sys.exit(f"STOP: {dst} already exists. Nothing was changed.")
for src, dst in copies:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def append(path, header, rows):
    new = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header)
        if new:
            w.writeheader()
        w.writerows(rows)


append(manifest_path, manifest_header, new_manifest)
append(transcripts_path, transcripts_header, new_transcripts)
excluded = sum(r["status"] == "excluded" for r in new_manifest)
print(f"Registered {len(new_manifest)} clips for {speaker} ({partition}): "
      f"{len(new_manifest) - excluded} ok, {excluded} excluded. "
      f"IDs {new_manifest[0]['clip_id']} to {new_manifest[-1]['clip_id']}.")
