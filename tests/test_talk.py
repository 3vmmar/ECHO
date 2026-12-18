"""The /talk page's recordings: up to 3 minutes, saved as clips of 5 to 20 s."""

import importlib.util
import io
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
RATE = 16000


@pytest.fixture
def talk(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("echo_app", ROOT / "app" / "app.py")
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    monkeypatch.setattr(app, "TALK_DIR", tmp_path / "talk")
    monkeypatch.setattr(app, "TALK_KEY", tmp_path / "consent" / "talk_key.csv")
    monkeypatch.setattr(app.paths, "MANIFEST_DIR", tmp_path / "manifests")
    app.app.secret_key = "test"
    client = app.app.test_client()
    r = client.post("/api/talk/start", json={"name": "A", "student_id": "1", "agree": True, "new_speaker": True})
    assert r.get_json()["id"] == "F01"
    return client, tmp_path / "talk" / "F01"


def send(client, seconds, silent=False):
    """Bursts of 4 s of noise with 0.6 s pauses."""
    t = np.arange(int(seconds * RATE)) / RATE
    audio = np.random.default_rng(0).normal(0, 0.1, len(t)) * (t % 4.6 < 4) * (not silent)
    f = io.BytesIO()
    sf.write(f, audio, RATE, format="WAV", subtype="PCM_16")
    f.seek(0)
    return client.post("/api/talk/clip", data={"audio": (f, "clip.wav")})


def test_a_three_minute_recording_becomes_clips_of_5_to_20_seconds(talk):
    client, folder = talk
    clips = send(client, 180).get_json()["clips"]
    assert len(clips) >= 9
    assert all(5 <= c["duration"] <= 20 and c["status"] == "pending" and c["text"] == "" for c in clips)
    assert [c["clip_id"] for c in clips] == [f"F01_{i:04d}" for i in range(1, len(clips) + 1)]
    assert {c["recording"] for c in clips} == {1}
    assert sum(c["duration"] for c in clips) == pytest.approx(180, abs=2), "no speech is lost between clips"
    for c in clips:
        info = sf.info(folder / f"{c['clip_id']}.wav")
        assert (info.samplerate, info.channels) == (RATE, 1)
        assert info.duration == pytest.approx(c["duration"], abs=0.01)


def test_a_short_recording_stays_one_clip_and_numbering_goes_on(talk):
    client, _ = talk
    first = send(client, 40).get_json()["clips"]
    second = send(client, 12).get_json()["clips"]
    assert len(second) == 1 and second[0]["duration"] == 12 and second[0]["recording"] == 2
    assert second[0]["clip_id"] == f"F01_{len(first) + 1:04d}"


def test_too_short_too_long_and_silent_recordings_save_nothing(talk):
    client, folder = talk
    for r in (send(client, 3), send(client, 190), send(client, 30, silent=True)):
        assert r.status_code == 400
    assert not list(folder.glob("*.wav"))
