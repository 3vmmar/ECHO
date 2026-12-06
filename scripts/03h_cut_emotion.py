"""Cut and register Egyptian vocal-style recordings (docs/emotion_recording).

Each recording holds the 8 sentences of configs/emotion_sentences.csv in order,
in one style, with a pause of about two seconds after each. Files are named
<speaker>_<style>_<take>, for example S07_sad_2.m4a. For each file this script
converts it to 16 kHz mono, cuts it at the 7 longest pauses and writes

- ECHO_DATA/emotion/<speaker>/<speaker>_E<sentence>_<style>_<take>.wav, eight clips
- one row per clip in ECHO_DATA/manifests/emotion_manifest.csv, partition "test"
  (every Egyptian vocal-style speaker is an evaluation speaker)

Speech is audio within CUT_TOP_DB (20 dB) of the loudest frame: phone
recordings have background noise only 30 to 40 dB below the voice, so the 35 dB
threshold of the read-script cutter finds no pauses (decision of 2026-12-06).

A recording whose pauses are too unclear can be cut at sentence ends given by
ear in configs/emotion_manual_cuts.json: {"<file name without extension>": [7
end times in seconds]}. Each time moves to the quietest point within
MANUAL_SEARCH_S, and each piece keeps its speech plus LEAD_IN_S on each side.

Recordings already cut are skipped. A recording without clear pauses and
without hand-given times is not cut. Clips shorter than 0.8 s or longer than 6 s are printed as CHECK: listen to
them, and to every clip, before the freeze, and mark a bad clip in the manifest
as status "excluded" with a reason (wrong words, noise, clipping, style not
acted). Decide by listening only, never from a model's output.

Usage: python scripts/03h_cut_emotion.py <folder of recordings>
"""

import csv
import json
import re
import sys
from pathlib import Path

import librosa
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo import paths  # noqa: E402
from echo.audio import LEAD_IN_S, SAMPLE_RATE, _quietest, convert, load, split_into_lines  # noqa: E402

PATTERN = re.compile(r"(S\d\d)_(happy|sad|angry|neutral)_([12])")
AUDIO = {".wav", ".m4a", ".mp3", ".ogg", ".opus", ".flac", ".aac", ".webm"}
SENTENCES = 8
CHECK_MIN_S, CHECK_MAX_S = 0.8, 6.0
BLOCKS_DIR = paths.WAV16K_DIR / "emotion_blocks"
CUT_TOP_DB = 20
MANUAL_SEARCH_S = 0.5


def manual_cuts():
    """{recording name: [sentence end times in s]} from configs/emotion_manual_cuts.json."""
    f = paths.CONFIG_DIR / "emotion_manual_cuts.json"
    if not f.exists():
        return {}
    return {k: v for k, v in json.loads(f.read_text(encoding="utf-8")).items() if not k.startswith("_")}


def cut_at(audio, ends_s, rate=SAMPLE_RATE, top_db=CUT_TOP_DB):
    """Bounds of len(ends_s) + 1 sentences cut near hand-given end times."""
    search = int(MANUAL_SEARCH_S * rate)
    cuts = [_quietest(audio, max(0, int(t * rate) - search), min(len(audio), int(t * rate) + search), rate)
            for t in ends_s]
    edges = [0] + cuts + [len(audio)]
    speech = librosa.effects.split(audio, top_db=top_db, frame_length=1024, hop_length=256)
    pad, bounds = int(LEAD_IN_S * rate), []
    for lo, hi in zip(edges[:-1], edges[1:]):
        inside = [(max(a, lo), min(b, hi)) for a, b in speech if b > lo and a < hi]
        if not inside:
            raise ValueError(f"no speech between {lo / rate:.2f} s and {hi / rate:.2f} s")
        bounds.append((max(lo, inside[0][0] - pad), min(hi, inside[-1][1] + pad)))
    return bounds


def cut(src, speaker, style, take):
    """Returns (rows, notes) for one recording, or raises ValueError if it cannot be cut."""
    wav = BLOCKS_DIR / f"{src.stem}.wav"
    convert(src, wav)
    audio = load(wav)
    by_ear = manual_cuts().get(src.stem)
    try:
        if by_ear is not None:
            if len(by_ear) != SENTENCES - 1:
                raise ValueError(f"{len(by_ear)} hand-given end times, expected {SENTENCES - 1}")
            bounds = cut_at(audio, by_ear)
        else:
            bounds, used, unused = split_into_lines(audio, SENTENCES, top_db=CUT_TOP_DB)
            if used < 1.5 * unused or used < 0.6:
                raise ValueError(f"no clear pause between sentences (shortest sentence pause {used:.2f} s, "
                                 f"longest pause inside a sentence {unused:.2f} s)")
    except ValueError:
        wav.unlink()
        raise
    out_dir = paths.EMOTION_DIR / speaker
    out_dir.mkdir(parents=True, exist_ok=True)
    rows, notes = [], []
    for i, (a, b) in enumerate(bounds, start=1):
        clip_id = f"{speaker}_E{i}_{style}_{take}"
        rel = f"emotion/{speaker}/{clip_id}.wav"
        if (paths.DATA_ROOT / rel).exists():
            raise ValueError(f"{rel} already exists")
        sf.write(paths.DATA_ROOT / rel, audio[a:b], SAMPLE_RATE, subtype="PCM_16")
        duration = (b - a) / SAMPLE_RATE
        if not CHECK_MIN_S <= duration <= CHECK_MAX_S:
            notes.append(f"CHECK {clip_id}: {duration:.1f} s")
        rows.append({"speaker_id": speaker, "partition": "test", "clip_id": clip_id, "sentence_id": i,
                     "intended_style": style, "take": take, "duration": round(duration, 3),
                     "wav_path": rel, "status": "ok", "exclusion_reason": ""})
    return rows, notes


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    folder = Path(sys.argv[1])
    manifest = paths.MANIFEST_DIR / "emotion_manifest.csv"
    header = (paths.CONFIG_DIR / "emotion_manifest_header.csv").read_text(encoding="utf-8").strip().split(",")
    files = sorted(f for f in folder.iterdir() if f.suffix.lower() in AUDIO)
    done, bad, failed, all_rows = 0, [], [], []
    for f in files:
        m = PATTERN.fullmatch(f.stem)
        if not m:
            bad.append(f.name)
            continue
        if (BLOCKS_DIR / f"{f.stem}.wav").exists():
            done += 1
            continue
        try:
            rows, notes = cut(f, *m.groups())
        except ValueError as e:
            failed.append(f"{f.name}: {e}")
            continue
        all_rows += rows
        how = " (cut at hand-given times)" if f.stem in manual_cuts() else ""
        print(f"{f.name}: 8 clips{how}, {sum(r['duration'] for r in rows):.1f} s of speech"
              + "".join(f"\n  {n}" for n in notes))
    if all_rows:
        new = not manifest.exists()
        manifest.parent.mkdir(parents=True, exist_ok=True)
        with open(manifest, "a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=header)
            if new:
                w.writeheader()
            w.writerows(all_rows)
    print(f"Registered {len(all_rows)} clips from {len(all_rows) // SENTENCES} recordings; "
          f"{done} recording(s) already cut.")
    for line in failed:
        print("NOT CUT " + line + ". Cut it by ear or record it again with longer pauses.")
    if bad:
        print("Not used (name is not <S##>_<happy|sad|angry|neutral>_<1|2>): " + ", ".join(bad))
