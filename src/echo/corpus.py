"""The diary and emotion corpora, read from the manifests in ECHO_DATA/manifests.

Interface
- diary_clips(partition): clips with status "ok", each a dict with
  speaker_id, clip_id, wav_path (absolute), reference, mixed_language and
  duration. The reference is the adjudicated transcript of the clip's
  transcript_version when one exists, otherwise the first pass.
- emotion_clips(partition): clips with status "ok", each a dict with
  speaker_id, clip_id, sentence_id, intended_style, take and wav_path.
- check(): a list of problems, empty when the corpus is consistent. Covers
  speakers outside configs/split.json or in the wrong partition, clips outside
  5 to 20 seconds, missing or non-16 kHz mono audio, duplicate clip ids and
  missing transcripts. Reads every partition for structure only and never
  returns reference text.

Pilot speakers have IDs P01, P02, ... and the partition "pilot". They are
never in configs/split.json and are used only to draft rules and check tools.

Invariant: requesting the "test" partition raises TestPartitionLocked unless
configs/frozen.json exists. This module is the single place that enforces
"test speakers are used only for the final evaluation".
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


def split():
    """{speaker_id: partition} from configs/split.json."""
    data = json.loads((paths.CONFIG_DIR / "split.json").read_text(encoding="utf-8"))
    return {s: p for p in PARTITIONS for s in data[p]}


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


def diary_clips(partition):
    _guard(partition)
    refs = _references()
    clips = []
    for row in _read("diary_manifest.csv"):
        if row["partition"] != partition or row["status"] != "ok":
            continue
        clips.append({
            "speaker_id": row["speaker_id"],
            "clip_id": row["clip_id"],
            "wav_path": str(paths.DATA_ROOT / row["wav_path"]),
            "reference": refs.get((row["clip_id"], row["transcript_version"])),
            "mixed_language": row["mixed_language"] == "1",
            "duration": float(row["duration"]),
        })
    return clips


def emotion_clips(partition):
    _guard(partition)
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
            if r["speaker_id"].startswith("P"):
                if r["partition"] != "pilot":
                    problems.append(f"{where}: pilot speaker {r['speaker_id']} must have partition pilot")
            elif r["speaker_id"] not in split_map:
                problems.append(f"{where}: speaker {r['speaker_id']} is not in configs/split.json")
            elif split_map[r["speaker_id"]] != r["partition"]:
                problems.append(f"{where}: partition {r['partition']} but split.json says "
                                f"{split_map[r['speaker_id']]}")
            if r["status"] != "ok":
                if r["status"] != "excluded" or not r.get("exclusion_reason"):
                    problems.append(f"{where}: status must be ok, or excluded with a reason")
                continue
            if is_diary and not MIN_S <= float(r["duration"]) <= MAX_S:
                problems.append(f"{where}: duration {r['duration']} s is outside 5 to 20 s")
            audio = _audio_problem(paths.DATA_ROOT / r["wav_path"])
            if audio:
                problems.append(f"{where}: {audio}")
            if is_diary and not refs.get((r["clip_id"], r["transcript_version"]), "").strip():
                problems.append(f"{where}: no transcript for version {r['transcript_version']}")
        for speaker, parts in speaker_parts.items():
            if len(parts) > 1:
                problems.append(f"{name}: speaker {speaker} appears in {sorted(parts)}")
    return problems
