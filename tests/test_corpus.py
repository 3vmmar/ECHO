"""Tests for echo.corpus: manifest checks and the test-partition guard.

Uses small synthetic manifests in a temporary folder, never real data.
"""

import csv
import json

import numpy as np
import pytest
import soundfile as sf

from echo import corpus, paths

MANIFEST = ["speaker_id", "partition", "clip_id", "source_recording", "start", "end", "duration",
            "environment", "wav_path", "transcript_version", "mixed_language",
            "second_annotated", "status", "exclusion_reason"]
TRANSCRIPTS = ["clip_id", "transcript_version", "pass", "annotator", "text"]


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        w.writerows(rows)


def clip(speaker, partition, cid, duration=8.0, status="ok", reason=""):
    return {"speaker_id": speaker, "partition": partition, "clip_id": cid,
            "source_recording": "r.ogg", "start": 0, "end": duration, "duration": duration,
            "environment": "home", "wav_path": f"clips/{cid}.wav", "transcript_version": "v1",
            "mixed_language": "0", "second_annotated": "0", "status": status,
            "exclusion_reason": reason}


@pytest.fixture
def data(tmp_path, monkeypatch):
    root, config = tmp_path / "data", tmp_path / "configs"
    (root / "clips").mkdir(parents=True)
    (root / "manifests").mkdir()
    config.mkdir()
    (config / "split.json").write_text(json.dumps(
        {"seed": 42, "train": ["S02"], "val": ["S03"], "test": ["S01"]}))
    monkeypatch.setattr(paths, "DATA_ROOT", root)
    monkeypatch.setattr(paths, "MANIFEST_DIR", root / "manifests")
    monkeypatch.setattr(paths, "CONFIG_DIR", config)
    for cid in ("S02_0001", "S03_0001", "S01_0001"):
        sf.write(root / "clips" / f"{cid}.wav", np.zeros(16000 * 8, dtype=np.float32), 16000)
    write_csv(root / "manifests" / "diary_manifest.csv", MANIFEST, [
        clip("S02", "train", "S02_0001"), clip("S03", "val", "S03_0001"),
        clip("S01", "test", "S01_0001")])
    write_csv(root / "manifests" / "transcripts.csv", TRANSCRIPTS, [
        {"clip_id": "S02_0001", "transcript_version": "v1", "pass": "first", "annotator": "YM", "text": "اول"},
        {"clip_id": "S02_0001", "transcript_version": "v1", "pass": "second", "annotator": "MZ", "text": "تاني"},
        {"clip_id": "S02_0001", "transcript_version": "v1", "pass": "adjudicated", "annotator": "MM", "text": "نهائي"},
        {"clip_id": "S03_0001", "transcript_version": "v1", "pass": "first", "annotator": "YM", "text": "فال"},
        {"clip_id": "S01_0001", "transcript_version": "v1", "pass": "first", "annotator": "YM", "text": "تست"}])
    return root, config


def test_test_partition_locked_until_frozen(data):
    _, config = data
    with pytest.raises(corpus.TestPartitionLocked):
        corpus.diary_clips("test")
    with pytest.raises(corpus.TestPartitionLocked):
        corpus.emotion_clips("test")
    (config / "frozen.json").write_text("{}")
    assert [c["clip_id"] for c in corpus.diary_clips("test")] == ["S01_0001"]
    with pytest.raises(corpus.TestPartitionLocked):
        corpus.emotion_clips("test")
    with pytest.raises(corpus.TestPartitionLocked):
        corpus.english_emotion_clips("test")
    (config / "frozen_emotion.json").write_text("{}")
    assert corpus.emotion_clips("test") == [] and corpus.english_emotion_clips("test") == []


EMOTION = ["speaker_id", "partition", "clip_id", "sentence_id", "intended_style", "take", "duration",
           "wav_path", "status", "exclusion_reason"]


def test_egyptian_vocal_style_clips_must_be_test_speakers(data):
    root = paths.DATA_ROOT
    (root / "emotion").mkdir()
    rows = []
    for speaker, partition in (("S02", "test"), ("S05", "train")):
        cid = f"{speaker}_E1_sad_1"
        sf.write(root / "emotion" / f"{cid}.wav", np.zeros(16000 * 2, dtype=np.float32), 16000)
        rows.append({"speaker_id": speaker, "partition": partition, "clip_id": cid, "sentence_id": 1,
                     "intended_style": "sad", "take": 1, "duration": 2.0, "wav_path": f"emotion/{cid}.wav",
                     "status": "ok", "exclusion_reason": ""})
    write_csv(root / "manifests" / "emotion_manifest.csv", EMOTION, rows)
    problems = [p for p in corpus.check() if "emotion_manifest" in p]
    assert len(problems) == 1 and "S05_E1_sad_1" in problems[0]


def test_unknown_partition_raises(data):
    with pytest.raises(ValueError):
        corpus.diary_clips("dev")


def test_reference_prefers_adjudicated(data):
    assert corpus.diary_clips("train")[0]["reference"] == "نهائي"
    assert corpus.diary_clips("val")[0]["reference"] == "فال"


def test_consistent_corpus_has_no_problems(data):
    assert corpus.check() == []


def test_check_finds_problems(data):
    root, _ = data
    sf.write(root / "clips" / "S02_0002.wav", np.zeros(16000 * 8, dtype=np.float32), 8000)
    write_csv(root / "manifests" / "diary_manifest.csv", MANIFEST, [
        clip("S02", "train", "S02_0001"),
        clip("S02", "val", "S02_0002"),            # wrong partition, 8 kHz, no transcript
        clip("S03", "val", "S03_0001", duration=25),  # too long
        clip("S03", "val", "S03_0001"),            # duplicate id
        clip("S99", "train", "S99_0001"),          # unknown speaker, missing audio
        clip("S01", "test", "S01_0001", status="excluded"),  # no reason
    ])
    text = "\n".join(corpus.check())
    for expected in ["S02_0002: partition val but the split says train", "8000 Hz",
                     "no transcript", "outside 5 to 20", "S03_0001 appears 2 times",
                     "S99 is not in the split files", "missing audio",
                     "excluded with a reason", "speaker S02 appears in"]:
        assert expected in text, expected


def test_check_never_returns_reference_text(data):
    root, _ = data
    write_csv(root / "manifests" / "diary_manifest.csv", MANIFEST,
              [clip("S01", "train", "S01_0001")])
    assert "تست" not in "\n".join(corpus.check())


def test_extra_sources_are_training_only_and_opt_in(data):
    root, _ = data
    sf.write(root / "clips" / "R01_0001.wav", np.zeros(16000 * 8, dtype=np.float32), 16000)
    rows = [clip("S02", "train", "S02_0001"), clip("S03", "val", "S03_0001"),
            clip("S01", "test", "S01_0001"), clip("R01", "train", "R01_0001")]
    write_csv(root / "manifests" / "diary_manifest.csv", MANIFEST, rows)
    with open(root / "manifests" / "transcripts.csv", "a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=TRANSCRIPTS).writerow(
            {"clip_id": "R01_0001", "transcript_version": "v1", "pass": "first", "annotator": "script", "text": "نص"})
    assert corpus.check() == []
    assert [c["clip_id"] for c in corpus.diary_clips("train")] == ["S02_0001"]
    both = corpus.diary_clips("train", sources=("natural", "read"))
    assert [(c["clip_id"], c["source"]) for c in both] == [("S02_0001", "natural"), ("R01_0001", "read")]
    rows[3] = clip("R01", "val", "R01_0001")
    write_csv(root / "manifests" / "diary_manifest.csv", MANIFEST, rows)
    assert any("diary training data only" in p for p in corpus.check())
    rows[3] = clip("T01", "test", "T01_0001")
    write_csv(root / "manifests" / "diary_manifest.csv", MANIFEST, rows)
    assert any("tts speaker T01 must be diary training data only" in p for p in corpus.check())
    rows[3] = clip("F01", "val", "F01_0001")
    write_csv(root / "manifests" / "diary_manifest.csv", MANIFEST, rows)
    assert any("free speaker F01 must be diary training data only" in p for p in corpus.check())
