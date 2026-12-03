"""Tests for echo.diary: save, edit, list and permanent delete in a temporary folder."""

import numpy as np
import pytest

from echo import diary, paths


@pytest.fixture(autouse=True)
def tmp_diary(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "DIARY_DIR", tmp_path / "diary")


def tone(seconds=6):
    t = np.arange(16000 * seconds) / 16000
    return (0.2 * np.sin(2 * np.pi * 200 * t)).astype(np.float32)


def test_save_keeps_asr_text_and_audio():
    entry_id = diary.save(tone(), "نص اولي", "A", style="neutral")
    e = diary.get(entry_id)
    assert e["asr_text"] == e["transcript"] == "نص اولي"
    assert e["style"] == "neutral" and e["duration"] == 6.0
    assert diary.audio_path(entry_id).exists()


def test_update_keeps_original():
    entry_id = diary.save(tone(), "نص اولي", "C")
    diary.update(entry_id, "نص معدل")
    e = diary.get(entry_id)
    assert (e["asr_text"], e["transcript"]) == ("نص اولي", "نص معدل")
    assert [ev["event"] for ev in e["events"]] == ["created", "edited"]


def test_entries_newest_first():
    first = diary.save(tone(), "a", "A")
    second = diary.save(tone(), "b", "A")
    ids = [e["id"] for e in diary.entries()]
    assert set(ids) == {first, second} and ids == sorted(ids, reverse=True)


def test_delete_removes_audio_and_record():
    entry_id = diary.save(tone(), "x", "A")
    wav = diary.audio_path(entry_id)
    diary.delete(entry_id)
    assert not wav.exists() and diary.entries() == []
    with pytest.raises(FileNotFoundError):
        diary.delete(entry_id)


def test_rejects_path_like_ids():
    with pytest.raises(ValueError):
        diary.get("../secret")
