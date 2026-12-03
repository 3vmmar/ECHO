"""Cut a recording of a reading script into one clip per script line.

The reader reads docs/reading_scripts/<script>.tsv in order and pauses about
two seconds between lines. This script converts the recording to 16 kHz mono,
cuts it at the (lines - 1) longest pauses and writes, like 03_convert_audio.py,

- ECHO_DATA/clips/<prefix>/<prefix>_0001.wav and onwards, one per script line
- <prefix>_segments.csv with the clip boundaries
- <prefix>_transcription_sheet.csv with each line's script text already in the
  text column and its style and any check in the notes column

Lines to listen to before registering are marked "CHECK" in the notes: a clip
outside 5 to 20 seconds, or a speaking rate far from the reader's usual rate
(a sign of a skipped, repeated or misplaced line). If the reading has no clear
pause between lines the script stops. Fix the text of a CHECK line to what was
actually said, then register with
    python scripts/03b_register_clips.py <clip folder> R03 --annotator script --environment read

Usage:
    python scripts/03d_cut_read_script.py <recording> <script id> <clip prefix>

Example: python scripts/03d_cut_read_script.py C:/ECHO_DATA/raw/sara_SC04.m4a SC04 D4
"""

import csv
import statistics
import sys
from pathlib import Path

import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo.audio import MAX_CLIP_S, MIN_CLIP_S, SAMPLE_RATE, convert, load, split_into_lines  # noqa: E402
from echo.paths import CLIPS_DIR, WAV16K_DIR  # noqa: E402

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "docs" / "reading_scripts"
RATE_TOLERANCE = 0.4  # flag lines more than 40% faster or slower than the median


def read_script(script_id):
    lines = []
    for raw in (SCRIPTS_DIR / f"{script_id}.tsv").read_text(encoding="utf-8").splitlines():
        if raw.strip() and not raw.startswith("#"):
            style, text = raw.split("\t")
            if style != "style":
                lines.append((style, text.strip()))
    return lines


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    src, script_id, prefix = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    lines = read_script(script_id)
    wav = WAV16K_DIR / f"{src.stem}.wav"
    clip_dir = CLIPS_DIR / prefix
    if wav.exists() or clip_dir.exists():
        sys.exit(f"STOP: {wav} or {clip_dir} already exists. Nothing was changed.")

    convert(src, wav)
    audio = load(wav)
    bounds, used, unused = split_into_lines(audio, len(lines))
    if used < 1.5 * unused or used < 0.6:
        wav.unlink()
        sys.exit(f"STOP: no clear pause between lines (shortest line pause {used:.2f} s, longest "
                 f"pause inside a line {unused:.2f} s). Cut this one by ear or re-record with "
                 f"longer pauses.")

    rates = [len(text.replace(" ", "")) / ((b - a) / SAMPLE_RATE)
             for (a, b), (_, text) in zip(bounds, lines)]
    median = statistics.median(rates)
    clip_dir.mkdir(parents=True)
    rows, flagged = [], 0
    for i, ((a, b), (style, text), rate) in enumerate(zip(bounds, lines, rates), start=1):
        clip_id = f"{prefix}_{i:04d}"
        duration = (b - a) / SAMPLE_RATE
        sf.write(clip_dir / f"{clip_id}.wav", audio[a:b], SAMPLE_RATE, subtype="PCM_16")
        checks = []
        if not MIN_CLIP_S <= duration <= MAX_CLIP_S:
            checks.append(f"length {duration:.1f} s")
        if abs(rate / median - 1) > RATE_TOLERANCE:
            checks.append(f"speaking rate {rate / median:.0%} of usual")
        flagged += bool(checks)
        note = f"read script {script_id} line {i}, style {style}"
        if checks:
            note += "; CHECK: " + ", ".join(checks)
        rows.append({"clip_id": clip_id, "source_recording": src.name,
                     "start": round(a / SAMPLE_RATE, 3), "end": round(b / SAMPLE_RATE, 3),
                     "duration": round(duration, 3), "text": text, "notes": note})

    with open(clip_dir / f"{prefix}_segments.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["clip_id", "source_recording", "start", "end", "duration"],
                           extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    with open(clip_dir / f"{prefix}_transcription_sheet.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["clip_id", "start", "end", "text", "notes"],
                           extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    print(f"{src.name}: {len(rows)} lines of {script_id}, {sum(r['duration'] for r in rows) / 60:.1f} "
          f"min kept; line pauses >= {used:.2f} s vs <= {unused:.2f} s inside lines.")
    print(f"{flagged} line(s) marked CHECK in {clip_dir / f'{prefix}_transcription_sheet.csv'}")
