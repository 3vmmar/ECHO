"""Import the English acted-emotion data (RAVDESS and CREMA-D) for the vocal-style classifier.

Training and model-choice data only for the Egyptian evaluation (decision of
2026-12-05). Keeps the four proposal styles (happy, sad, angry, neutral) and
drops the others. Speakers are split into train, validation and test once, per
dataset and gender, with seed 42, and the split is written to
configs/split_english_emotion.json. English test speakers are only an
in-language reference; they are scored once, after the freeze.

Expects
- RAVDESS speech audio unzipped in ECHO_DATA/public/ravdess/audio/Actor_01 ... Actor_24
  (Zenodo record 1188976, Audio_Speech_Actors_01-24.zip, CC BY-NC-SA 4.0)
- CREMA-D AudioWAV in ECHO_DATA/public/cremad/repo/AudioWAV, with
  VideoDemographics.csv beside it (github.com/CheyneyComputerScience/CREMA-D, ODbL 1.0)

Writes 16 kHz mono copies to ECHO_DATA/public/<dataset>/wav16k/ and
ECHO_DATA/manifests/english_emotion_manifest.csv. Refuses to run twice.

Usage: python scripts/03g_import_english_emotion.py
"""

import csv
import json
import random
from concurrent.futures import ThreadPoolExecutor
import sys
from pathlib import Path

import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo import paths  # noqa: E402
from echo.audio import convert  # noqa: E402

SEED = 42
SHARE = {"val": 0.15, "test": 0.15}   # of each dataset's speakers, per gender; the rest train
MIN_SECONDS = 0.5
RAVDESS_STYLES = {"01": "neutral", "03": "happy", "04": "sad", "05": "angry"}
RAVDESS_INTENSITY = {"01": "normal", "02": "strong"}
CREMAD_STYLES = {"NEU": "neutral", "HAP": "happy", "SAD": "sad", "ANG": "angry"}
CREMAD_INTENSITY = {"LO": "low", "MD": "medium", "HI": "high", "XX": "unspecified"}
FIELDS = ["dataset", "speaker_id", "gender", "partition", "clip_id", "intended_style", "intensity",
          "sentence", "duration", "wav_path", "status", "exclusion_reason"]

PUBLIC = paths.DATA_ROOT / "public"
SPLIT_FILE = paths.CONFIG_DIR / "split_english_emotion.json"
MANIFEST = paths.MANIFEST_DIR / "english_emotion_manifest.csv"


def ravdess(name):
    """03-01-05-02-01-01-12 -> (style, intensity, sentence, actor) or None for other styles."""
    modality, channel, emo, intensity, statement, _, actor = name.split("-")
    if modality != "03" or channel != "01" or emo not in RAVDESS_STYLES:
        return None
    return RAVDESS_STYLES[emo], RAVDESS_INTENSITY[intensity], statement, actor


def cremad(name):
    """1001_DFA_ANG_XX -> (style, intensity, sentence, actor) or None for other styles."""
    actor, sentence, emo, level = name.split("_")
    if emo not in CREMAD_STYLES:
        return None
    return CREMAD_STYLES[emo], CREMAD_INTENSITY[level], sentence, actor


def make_split(genders):
    """{dataset: {gender: [speakers]}} -> {"train": [...], "val": [...], "test": [...]}."""
    rng = random.Random(SEED)
    out = {"seed": SEED, "unit": "speaker", "method": "per dataset and gender, shuffled, 15% val, 15% test",
           "train": [], "val": [], "test": []}
    for dataset in sorted(genders):
        for gender in sorted(genders[dataset]):
            speakers = sorted(genders[dataset][gender])
            rng.shuffle(speakers)
            n_val, n_test = (max(1, round(SHARE[p] * len(speakers))) for p in ("val", "test"))
            out["val"] += speakers[:n_val]
            out["test"] += speakers[n_val:n_val + n_test]
            out["train"] += speakers[n_val + n_test:]
    for p in ("train", "val", "test"):
        out[p].sort()
    return out


def collect():
    items = []
    for f in sorted((PUBLIC / "ravdess" / "audio").glob("Actor_*/*.wav")):
        parsed = ravdess(f.stem)
        if parsed:
            style, intensity, sentence, actor = parsed
            items.append(("ravdess", f"ravdess_{actor}", "male" if int(actor) % 2 else "female",
                          f.stem, style, intensity, sentence, f))
    demo = {}
    with open(PUBLIC / "cremad" / "repo" / "VideoDemographics.csv", newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            demo[row["ActorID"]] = row["Sex"].strip().lower()
    for f in sorted((PUBLIC / "cremad" / "repo" / "AudioWAV").glob("*.wav")):
        parsed = cremad(f.stem)
        if parsed:
            style, intensity, sentence, actor = parsed
            items.append(("cremad", f"cremad_{actor}", demo[actor], f.stem, style, intensity, sentence, f))
    return items


if __name__ == "__main__":
    if MANIFEST.exists():
        sys.exit(f"STOP: {MANIFEST} already exists. Nothing was changed.")
    items = collect()
    if not items:
        sys.exit("STOP: no RAVDESS or CREMA-D audio found under ECHO_DATA/public.")
    genders = {}
    for dataset, speaker, gender, *_ in items:
        genders.setdefault(dataset, {}).setdefault(gender, set()).add(speaker)
    split = make_split(genders)
    if SPLIT_FILE.exists():
        saved = json.loads(SPLIT_FILE.read_text(encoding="utf-8"))
        if {p: saved[p] for p in ("train", "val", "test")} != {p: split[p] for p in ("train", "val", "test")}:
            sys.exit(f"STOP: {SPLIT_FILE} differs from the split this data gives. Nothing was changed.")
    else:
        SPLIT_FILE.write_text(json.dumps(split, indent=1) + "\n", encoding="utf-8")
    partition = {s: p for p in ("train", "val", "test") for s in split[p]}

    def row(item):
        dataset, speaker, gender, stem, style, intensity, sentence, src = item
        rel = f"public/{dataset}/wav16k/{stem}.wav"
        dst = paths.DATA_ROOT / rel
        status, reason, duration = "ok", "", 0.0
        try:
            if not dst.exists():
                convert(src, dst)
            duration = sf.info(dst).duration
            if duration < MIN_SECONDS:
                status, reason = "excluded", f"shorter than {MIN_SECONDS} s"
        except Exception as e:  # a few CREMA-D files are known to be empty or broken
            status, reason = "excluded", f"unreadable: {type(e).__name__}"
        return {"dataset": dataset, "speaker_id": speaker, "gender": gender,
                "partition": partition[speaker], "clip_id": f"{dataset}_{stem}",
                "intended_style": style, "intensity": intensity, "sentence": sentence,
                "duration": round(duration, 3), "wav_path": rel, "status": status,
                "exclusion_reason": reason}

    rows = []
    with ThreadPoolExecutor(8) as pool:   # ffmpeg runs in its own process, so threads convert in parallel
        for i, r in enumerate(pool.map(row, items), 1):   # map keeps the input order
            rows.append(r)
            if i % 500 == 0 or i == len(items):
                print(f"converted {i}/{len(items)}", flush=True)

    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with open(MANIFEST, "x", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    for p in ("train", "val", "test"):
        ok = [r for r in rows if r["partition"] == p and r["status"] == "ok"]
        print(f"{p}: {len(split[p])} speakers, {len(ok)} clips, {sum(r['duration'] for r in ok) / 3600:.2f} h")
    excluded = [r for r in rows if r["status"] != "ok"]
    print(f"{len(excluded)} clip(s) excluded: " + ", ".join(f"{r['clip_id']} ({r['exclusion_reason']})"
                                                         for r in excluded[:10]))
