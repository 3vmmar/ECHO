"""Convert and register acted-emotion recordings.

Reads every audio file in a folder named <speaker>_E<sentence>_<style>_<take>.<ext>,
for example S07_E3_sad_2.m4a. Converts each one to 16 kHz mono WAV in
ECHO_DATA/emotion/<speaker>/ and appends one row per clip to
manifests/emotion_manifest.csv with partition "test": every Egyptian vocal-style
speaker is an evaluation speaker (decision of 2026-12-05). For recordings that
hold all eight sentences in one file, use 03h_cut_emotion.py instead.

Files that are already registered are skipped. Files with names that do not
follow the pattern are listed and not registered.

Usage: python scripts/03c_register_emotion.py <folder of recordings>
"""

import csv
import re
import sys
from pathlib import Path

import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo import paths  # noqa: E402
from echo.audio import convert  # noqa: E402

PATTERN = re.compile(r"(S\d\d)_E([1-8])_(happy|sad|angry|neutral)_([12])")
AUDIO = {".wav", ".m4a", ".mp3", ".ogg", ".opus", ".flac", ".aac", ".webm"}

if len(sys.argv) != 2:
    sys.exit(__doc__)
folder = Path(sys.argv[1])
manifest_path = paths.MANIFEST_DIR / "emotion_manifest.csv"
header = (paths.CONFIG_DIR / "emotion_manifest_header.csv").read_text(encoding="utf-8").strip().split(",")
known = ({r["clip_id"] for r in csv.DictReader(open(manifest_path, encoding="utf-8"))}
         if manifest_path.exists() else set())

rows, bad, skipped = [], [], 0
for f in sorted(folder.iterdir()):
    if f.suffix.lower() not in AUDIO:
        continue
    m = PATTERN.fullmatch(f.stem)
    if not m:
        bad.append(f.name)
        continue
    clip_id = f.stem
    if clip_id in known:
        skipped += 1
        continue
    speaker, sentence, style, take = m.groups()
    wav_rel = f"emotion/{speaker}/{clip_id}.wav"
    convert(f, paths.DATA_ROOT / wav_rel)
    duration = sf.info(paths.DATA_ROOT / wav_rel).duration
    rows.append({"speaker_id": speaker, "partition": "test", "clip_id": clip_id,
                 "sentence_id": sentence, "intended_style": style, "take": take,
                 "duration": round(duration, 3), "wav_path": wav_rel, "status": "ok",
                 "exclusion_reason": ""})
    known.add(clip_id)

if rows:
    new = not manifest_path.exists()
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with open(manifest_path, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=header)
        if new:
            w.writeheader()
        w.writerows(rows)
print(f"Registered {len(rows)} clips, skipped {skipped} already registered.")
if bad:
    print(f"{len(bad)} file(s) not registered (name does not match "
          f"S##_E<1-8>_<happy|sad|angry|neutral>_<1|2>):")
    for name in bad:
        print("  " + name)
