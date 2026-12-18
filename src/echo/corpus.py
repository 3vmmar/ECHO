"""The diary and emotion corpora, read from the manifests in ECHO_DATA/manifests.

Interface
- diary_clips(partition, sources=DEFAULT_SOURCES): clips with status "ok", each
  a dict with speaker_id, clip_id, wav_path (absolute), reference,
  mixed_language, source and duration. Only the listed data sources are
  returned. The reference is the adjudicated transcript of the clip's
  transcript_version when one exists, otherwise the first pass.
- source(speaker_id): the data source a speaker ID belongs to.
- emotion_clips(partition): the Egyptian acted vocal-style clips with status
  "ok", each a dict with speaker_id, clip_id, sentence_id, intended_style, take
  and wav_path. Every Egyptian vocal-style speaker is an evaluation speaker,
  so all of them are in partition "test" (decision of 2026-12-05).
- english_emotion_clips(partition): the English acted clips (RAVDESS and
  CREMA-D) with status "ok", split by speaker in configs/split_english_emotion.json;
  each a dict with dataset, speaker_id, clip_id, intended_style, intensity and
  wav_path.
- split(): {speaker_id: partition} from configs/split.json (natural-speech
  speakers) and configs/split_public.json (MGB-3 programmes).
- check(): a list of problems, empty when the corpus is consistent. Covers
  speakers outside both split files or in the wrong partition, clips outside
  5 to 20 seconds (1 to 30 for public data), missing or non-16 kHz mono audio, duplicate clip ids and
  missing transcripts. Reads every partition for structure only and never
  returns reference text.

Data sources, by the first letter of the speaker ID
- S01 to S24, "natural": the natural-speech corpus in configs/split.json.
- M12, M13, ..., "public": MGB-3 Egyptian broadcast speech, one ID per
  programme (M + programme number) because MGB-3 has no speaker labels. Whole
  programmes are split into train, validation and test by
  configs/split_public.json. Clips may be 1 to 30 seconds.
Natural and public data are the default sources in every partition; validation
and test currently hold public programmes only (decision of 2026-12-03).
- P01, P02, ..., "pilot": partition "pilot"; drafts rules and checks tools.
- R01, R02, ..., "read": people reading a prepared script.
- F01, F02, ..., "free": people talking freely; the transcript is typed from the
  audio by the team (app page /talk).
- T01, T02, ..., "tts": synthetic speech, one ID per synthetic voice.
Read, free and TTS data are training-only extensions beyond the proposal:
partition "train", never in validation or test, and used only by LoRA
configurations that list them in "extra_sources". A reader or free speaker must
not be one of the 24 corpus speakers, and no TTS voice may be cloned from a
corpus speaker, or the speaker split would leak.

Invariant: requesting the "test" partition raises TestPartitionLocked unless
configs/frozen.json exists (diary clips) or configs/frozen_emotion.json exists
(vocal-style clips, Egyptian and English). This module is the single place that
enforces "test speakers are used only for the final evaluation".
"""

import csv
import json
from collections import Counter

import soundfile as sf

from echo import paths

PARTITIONS = ("train", "val", "test")
ALL_PARTITIONS = PARTITIONS + ("pilot",)
MIN_S, MAX_S = 5.0, 20.0


class TestPartitionLocked(PermissionError):
    pass


def _frozen_file():
    return paths.CONFIG_DIR / "frozen.json"


SPLIT_FILES = ("split.json", "split_public.json")


def split():
    """{speaker_id: partition} from configs/split.json and configs/split_public.json."""
    out = {}
    for name in SPLIT_FILES:
        path = paths.CONFIG_DIR / name
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            out.update({s: p for p in PARTITIONS for s in data[p]})
    return out


def _read(name):
    path = paths.MANIFEST_DIR / name
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _guard(partition):
    if partition not in ALL_PARTITIONS:
        raise ValueError(f"unknown partition {partition!r}")
    if partition == "test" and not _frozen_file().exists():
        raise TestPartitionLocked(
            "The test partition is locked until configs/frozen.json exists "
            "(scripts/08_freeze_protocol.py).")


def _references():
    """{(clip_id, transcript_version): text}, adjudicated preferred over first."""
    refs, rank = {}, {"first": 0, "adjudicated": 1}
    best = {}
    for row in _read("transcripts.csv"):
        key, r = (row["clip_id"], row["transcript_version"]), rank.get(row["pass"], -1)
        if r >= 0 and r >= best.get(key, -1):
            best[key], refs[key] = r, row["text"]
    return refs


SOURCES = {"S": "natural", "P": "pilot", "R": "read", "F": "free", "T": "tts", "M": "public"}
DEFAULT_SOURCES = ("natural", "public")
EXTRA_SOURCES = ("read", "free", "tts")
PUBLIC_MIN_S, PUBLIC_MAX_S = 1.0, 30.0


def source(speaker_id):
    return SOURCES.get(speaker_id[:1], "unknown")


def diary_clips(partition, sources=DEFAULT_SOURCES):
    _guard(partition)
    if partition == "pilot":
        sources = ("pilot",)
    refs = _references()
    clips = []
    for row in _read("diary_manifest.csv"):
        if row["partition"] != partition or row["status"] != "ok":
            continue
        if source(row["speaker_id"]) not in sources:
            continue
        clips.append({
            "speaker_id": row["speaker_id"],
            "clip_id": row["clip_id"],
            "wav_path": str(paths.DATA_ROOT / row["wav_path"]),
            "reference": refs.get((row["clip_id"], row["transcript_version"])),
            "mixed_language": row["mixed_language"] == "1",
            "source": source(row["speaker_id"]),
            "duration": float(row["duration"]),
        })
    return clips


def emotion_frozen_file():
    return paths.CONFIG_DIR / "frozen_emotion.json"


def _emotion_guard(partition):
    if partition not in PARTITIONS:
        raise ValueError(f"unknown partition {partition!r}")
    if partition == "test" and not emotion_frozen_file().exists():
        raise TestPartitionLocked(
            "Vocal-style test speakers are locked until configs/frozen_emotion.json exists "
            "(python scripts/10_train_emotion.py --freeze).")


def english_emotion_clips(partition):
    _emotion_guard(partition)
    return [{
        "dataset": row["dataset"],
        "speaker_id": row["speaker_id"],
        "clip_id": row["clip_id"],
        "intended_style": row["intended_style"],
        "intensity": row["intensity"],
        "wav_path": str(paths.DATA_ROOT / row["wav_path"]),
    } for row in _read("english_emotion_manifest.csv")
        if row["partition"] == partition and row["status"] == "ok"]


def emotion_clips(partition):
    _emotion_guard(partition)
    return [{
        "speaker_id": row["speaker_id"],
        "clip_id": row["clip_id"],
        "sentence_id": int(row["sentence_id"]),
        "intended_style": row["intended_style"],
        "take": int(row["take"]),
        "wav_path": str(paths.DATA_ROOT / row["wav_path"]),
    } for row in _read("emotion_manifest.csv")
        if row["partition"] == partition and row["status"] == "ok"]


def _audio_problem(path):
    if not path.exists():
        return "missing audio"
    info = sf.info(path)
    if info.samplerate != 16000 or info.channels != 1:
        return f"audio is {info.samplerate} Hz, {info.channels} channels (need 16 kHz mono)"
    return None


def check():
    split_map = split()
    problems = []
    refs = _references()
    for name, is_diary in (("diary_manifest.csv", True), ("emotion_manifest.csv", False)):
        rows = _read(name)
        for clip_id, n in Counter(r["clip_id"] for r in rows).items():
            if n > 1:
                problems.append(f"{name}: clip id {clip_id} appears {n} times")
        speaker_parts = {}
        for r in rows:
            where = f"{name}: {r['clip_id']}"
            speaker_parts.setdefault(r["speaker_id"], set()).add(r["partition"])
            if not is_diary:
                if r["partition"] != "test" or source(r["speaker_id"]) != "natural":
                    problems.append(f"{where}: Egyptian vocal-style clips must come from an S## "
                                    f"speaker in partition test")
            elif r["speaker_id"].startswith("P"):
                if r["partition"] != "pilot":
                    problems.append(f"{where}: pilot speaker {r['speaker_id']} must have partition pilot")
            elif source(r["speaker_id"]) in EXTRA_SOURCES:
                if r["partition"] != "train" or not is_diary:
                    problems.append(f"{where}: {source(r['speaker_id'])} speaker {r['speaker_id']} "
                                    f"must be diary training data only")
            elif r["speaker_id"] not in split_map:
                problems.append(f"{where}: speaker {r['speaker_id']} is not in the split files")
            elif split_map[r["speaker_id"]] != r["partition"]:
                problems.append(f"{where}: partition {r['partition']} but the split says "
                                f"{split_map[r['speaker_id']]}")
            if r["status"] != "ok":
                if r["status"] != "excluded" or not r.get("exclusion_reason"):
                    problems.append(f"{where}: status must be ok, or excluded with a reason")
                continue
            low, high = ((PUBLIC_MIN_S, PUBLIC_MAX_S) if source(r["speaker_id"]) == "public"
                         else (MIN_S, MAX_S))
            if is_diary and not low <= float(r["duration"]) <= high:
                problems.append(f"{where}: duration {r['duration']} s is outside {low:g} to {high:g} s")
            audio = _audio_problem(paths.DATA_ROOT / r["wav_path"])
            if audio:
                problems.append(f"{where}: {audio}")
            if is_diary and not refs.get((r["clip_id"], r["transcript_version"]), "").strip():
                problems.append(f"{where}: no transcript for version {r['transcript_version']}")
        for speaker, parts in speaker_parts.items():
            if len(parts) > 1:
                problems.append(f"{name}: speaker {speaker} appears in {sorted(parts)}")
    return problems
