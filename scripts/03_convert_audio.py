"""Convert one raw recording to 16 kHz mono WAV and cut it into clips.

Usage:
    python scripts/03_convert_audio.py <raw recording> <clip prefix>

For example `python scripts/03_convert_audio.py C:/ECHO_DATA/raw/S07_rec1.ogg S07`.

Writes
- ECHO_DATA/wav16k/<recording stem>.wav
- ECHO_DATA/clips/<prefix>/<prefix>_0001.wav and onwards, 5 to 20 seconds each
- ECHO_DATA/clips/<prefix>/<prefix>_segments.csv: clip boundaries in the source
- ECHO_DATA/clips/<prefix>/<prefix>_transcription_sheet.csv: one row per clip
  with an empty text column, for transcribing by ear (UTF-8 with BOM so Excel
  shows Arabic correctly)

The original is never modified. The script stops if any output already exists.
"""

import csv
import sys
from pathlib import Path

import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo.audio import SAMPLE_RATE, convert, load, split_at_pauses  # noqa: E402
from echo.paths import CLIPS_DIR, WAV16K_DIR  # noqa: E402

if len(sys.argv) != 3:
    sys.exit(__doc__)
src, prefix = Path(sys.argv[1]), sys.argv[2]
wav = WAV16K_DIR / f"{src.stem}.wav"
clip_dir = CLIPS_DIR / prefix
if wav.exists() or clip_dir.exists():
    sys.exit(f"STOP: {wav} or {clip_dir} already exists. Nothing was changed.")

convert(src, wav)
audio = load(wav)
bounds = split_at_pauses(audio)
clip_dir.mkdir(parents=True)

rows = []
for i, (a, b) in enumerate(bounds, start=1):
    clip_id = f"{prefix}_{i:04d}"
    sf.write(clip_dir / f"{clip_id}.wav", audio[a:b], SAMPLE_RATE, subtype="PCM_16")
    rows.append({"clip_id": clip_id, "source_recording": src.name,
                 "start": round(a / SAMPLE_RATE, 3), "end": round(b / SAMPLE_RATE, 3),
                 "duration": round((b - a) / SAMPLE_RATE, 3)})

with open(clip_dir / f"{prefix}_segments.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

with open(clip_dir / f"{prefix}_transcription_sheet.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow(["clip_id", "start", "end", "text", "notes"])
    for r in rows:
        writer.writerow([r["clip_id"], r["start"], r["end"], "", ""])

total = len(audio) / SAMPLE_RATE
kept = sum(r["duration"] for r in rows)
print(f"{src.name}: {total:.1f} s -> {len(rows)} clips, {kept:.1f} s kept "
      f"(lengths {min(r['duration'] for r in rows):.1f} to {max(r['duration'] for r in rows):.1f} s)")
print(f"Clips and sheets in {clip_dir}")
