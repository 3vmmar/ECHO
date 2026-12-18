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


def test_profiles_keep_diaries_apart():
    a = diary.create_profile("Mona", pin="1234")
    b = diary.create_profile("Omar")
    ea = diary.save(tone(), "يومية منى", "C", profile=a)
    diary.save(tone(), "يومية عمر", "C", profile=b)
    assert [e["id"] for e in diary.entries(a)] == [ea]
    assert {p["name"]: p["has_pin"] for p in diary.profiles()} == {"Mona": True, "Omar": False}
    assert diary.check_pin(a, "1234") and not diary.check_pin(a, "0000") and not diary.check_pin(a, None)
    assert diary.check_pin(b, None)
    assert "1234" not in (paths.DIARY_DIR / "profiles.json").read_text(encoding="utf-8")


def test_profile_rules_and_delete():
    with pytest.raises(ValueError):
        diary.create_profile("x", pin="12")
    a = diary.create_profile("Sara")
    with pytest.raises(ValueError):
        diary.create_profile("sara")
    entry_id = diary.save(tone(), "نص", "C", profile=a)
    diary.delete_profile(a)
    assert diary.profiles() == [] and diary.entries() == []
    assert not diary.audio_path(entry_id).exists()
