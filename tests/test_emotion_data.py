"""Tests for the vocal-style data scripts: English file-name parsing, the English
speaker split and cutting an Egyptian recording into its eight sentences.
Synthetic audio only."""

import importlib.util
from pathlib import Path

import numpy as np
import soundfile as sf

from echo import paths

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def script(name):
    spec = importlib.util.spec_from_file_location(name.replace(".py", ""), SCRIPTS / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_english_file_names_keep_only_the_four_styles():
    imp = script("03g_import_english_emotion.py")
    assert imp.ravdess("03-01-05-02-01-01-12") == ("angry", "strong", "01", "12")
    assert imp.ravdess("03-01-02-01-01-01-12") is None          # calm
    assert imp.ravdess("03-02-05-01-01-01-12") is None          # song
    assert imp.ravdess("03-01-01-01-02-02-07") == ("neutral", "normal", "02", "07")
    assert imp.cremad("1001_DFA_ANG_XX") == ("angry", "unspecified", "DFA", "1001")
    assert imp.cremad("1091_IEO_HAP_HI") == ("happy", "high", "IEO", "1091")
    assert imp.cremad("1001_DFA_FEA_XX") is None


def test_english_split_is_by_speaker_balanced_and_deterministic():
    imp = script("03g_import_english_emotion.py")
    genders = {"ravdess": {"male": {f"ravdess_{i:02d}" for i in range(1, 25, 2)},
                           "female": {f"ravdess_{i:02d}" for i in range(2, 25, 2)}},
               "cremad": {"male": {f"cremad_{i}" for i in range(1001, 1049)},
                          "female": {f"cremad_{i}" for i in range(1049, 1092)}}}
    a, b = imp.make_split(genders), imp.make_split(genders)
    assert a == b
    parts = [set(a[p]) for p in ("train", "val", "test")]
    assert not (parts[0] & parts[1]) and not (parts[0] & parts[2]) and not (parts[1] & parts[2])
    assert sum(map(len, parts)) == 24 + 91
    for p in ("val", "test"):
        assert sum(s.startswith("ravdess") for s in a[p]) == 4      # 2 male, 2 female
        assert 1 <= sum(int(s[-2:]) % 2 for s in a[p] if s.startswith("ravdess")) <= 3


def test_cutting_a_recording_gives_eight_clips_in_test(tmp_path, monkeypatch):
    cut = script("03h_cut_emotion.py")
    monkeypatch.setattr(paths, "DATA_ROOT", tmp_path)
    monkeypatch.setattr(paths, "EMOTION_DIR", tmp_path / "emotion")
    monkeypatch.setattr(cut, "BLOCKS_DIR", tmp_path / "blocks")
    sr, rng = 16000, np.random.default_rng(0)
    parts = [np.zeros(sr // 2)]
    for k in range(8):
        t = np.arange(int(sr * (1.5 + 0.1 * k))) / sr
        parts += [0.3 * np.sin(2 * np.pi * (150 + 10 * k) * t), np.zeros(2 * sr)]
    audio = (np.concatenate(parts) + 1e-4 * rng.standard_normal(sum(map(len, parts)))).astype(np.float32)
    src = tmp_path / "S07_sad_2.wav"
    sf.write(src, audio, sr)
    rows, notes = cut.cut(src, "S07", "sad", "2")
    assert [r["clip_id"] for r in rows] == [f"S07_E{i}_sad_2" for i in range(1, 9)]
    assert {r["partition"] for r in rows} == {"test"} and not notes
    assert all((tmp_path / r["wav_path"]).exists() for r in rows)
    assert all(0 <= r["duration"] - (1.5 + 0.1 * i) <= 2 * cut.LEAD_IN_S + 0.1 for i, r in enumerate(rows))


def test_hand_given_end_times_move_into_the_pauses(tmp_path, monkeypatch):
    cut = script("03h_cut_emotion.py")
    monkeypatch.setattr(paths, "DATA_ROOT", tmp_path)
    monkeypatch.setattr(paths, "EMOTION_DIR", tmp_path / "emotion")
    monkeypatch.setattr(paths, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(cut, "BLOCKS_DIR", tmp_path / "blocks")
    sr, rng = 16000, np.random.default_rng(0)
    parts, ends = [np.zeros(sr // 2)], []
    for k in range(8):           # 1.5 s sentences, only 0.4 s apart: too close for the automatic cut
        t = np.arange(int(1.5 * sr)) / sr
        parts += [0.3 * np.sin(2 * np.pi * (150 + 10 * k) * t), np.zeros(int(0.4 * sr))]
        ends.append(sum(map(len, parts)) / sr - 0.2)
    audio = (np.concatenate(parts) + 1e-3 * rng.standard_normal(sum(map(len, parts)))).astype(np.float32)
    src = tmp_path / "S07_happy_1.wav"
    sf.write(src, audio, sr)
    given = [round(e) for e in ends[:-1]]                # whole seconds, as a listener gives them
    assert max(abs(g - e) for g, e in zip(given, ends)) >= 0.3
    (tmp_path / "emotion_manual_cuts.json").write_text(f'{{"S07_happy_1": {given}}}', encoding="utf-8")
    rows, notes = cut.cut(src, "S07", "happy", "1")
    assert len(rows) == 8 and not notes
    # each clip holds its whole sentence and none of its neighbours
    starts = [0.5 + k * 1.9 for k in range(8)]
    for k, (a, b) in enumerate(cut.cut_at(audio, given)):
        assert a / sr <= starts[k] + 0.05 and b / sr >= starts[k] + 1.45
        assert (k == 0 or a / sr > starts[k] - 0.4) and (k == 7 or b / sr < starts[k] + 1.9)
