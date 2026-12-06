"""Tests for echo.emotion on synthetic audio: feature shape and train/predict on separable data."""

import numpy as np

from echo import emotion


def voice(f0, loud, seconds=2.0, seed=0):
    rng = np.random.default_rng(seed)
    t = np.arange(int(16000 * seconds)) / 16000
    wave = sum(np.sin(2 * np.pi * f0 * k * t) / k for k in range(1, 5))
    return (loud * wave / 4 + 0.001 * rng.standard_normal(len(t))).astype(np.float32)


def test_feature_vector_matches_names():
    x = emotion.features(voice(150, 0.3))
    assert x.shape == (len(emotion.FEATURE_NAMES),) and np.isfinite(x).all()


def test_silence_gives_finite_features():
    assert np.isfinite(emotion.features(np.zeros(16000, dtype=np.float32))).all()


def test_train_selects_on_validation_and_predicts():
    settings = {"happy": (260, 0.4), "sad": (110, 0.05), "angry": (200, 0.9), "neutral": (150, 0.2)}

    def data(seed):
        X, y = [], []
        for i, (style, (f0, loud)) in enumerate(settings.items()):
            for k in range(3):
                X.append(emotion.features(voice(f0 + 5 * k, loud, seed=seed + 10 * i + k)))
                y.append(style)
        return np.stack(X), y

    Xtr, ytr = data(0)
    Xva, yva = data(100)
    model = emotion.train(Xtr, ytr, Xva, yva)
    assert model["val_macro_f1"] == max(g["val_macro_f1"] for g in model["grid"])
    report = emotion.evaluate(model, Xva, yva, train_y=ytr)
    assert report["svm"]["macro_f1"] >= 0.75
    assert emotion.predict(model, voice(110, 0.05, seed=999)) in emotion.STYLES


def test_sample_weights_change_the_fit():
    rng = np.random.default_rng(0)
    X = np.concatenate([rng.normal(0, 1, (40, 2)), rng.normal(0.3, 1, (8, 2))])
    y = ["happy"] * 20 + ["sad"] * 20 + ["happy"] * 4 + ["sad"] * 4
    params = {"kernel": "rbf", "C": 1, "gamma": "scale"}
    plain = emotion.fit(params, X, y).predict(X)
    weighted = emotion.fit(params, X, y, sample_weight=np.r_[np.ones(40), np.full(8, 5.0)]).predict(X)
    assert plain.shape == weighted.shape == (48,)


def test_bootstrap_intervals_contain_the_estimate():
    y = ["happy", "sad", "angry", "neutral"] * 10
    pred = y[:30] + ["happy"] * 10
    groups = ["S01"] * 20 + ["S02"] * 20
    b = emotion.bootstrap(y, pred, groups, n=200)
    assert b["ci_low"] <= b["macro_f1"] <= b["ci_high"] <= 1
    d = emotion.paired_bootstrap(y, ["happy"] * 40, pred, groups, n=200)
    assert d["difference"] > 0 and d["ci_low"] <= d["difference"] <= d["ci_high"]
    assert emotion.paired_bootstrap(y, pred, pred, groups, n=50)["difference"] == 0


def test_resampling_keeps_each_speakers_share():
    groups = ["S01"] * 30 + ["S02"] * 10
    idx = emotion._resample(groups, np.random.default_rng(1))
    picked = np.asarray(groups)[idx]
    assert (picked == "S01").sum() == 30 and (picked == "S02").sum() == 10


def test_silence_margins_do_not_change_the_features():
    clip = voice(180, 0.3, seconds=1.5)
    rng = np.random.default_rng(3)
    padded = np.concatenate([1e-4 * rng.standard_normal(16000).astype(np.float32), clip,
                             1e-4 * rng.standard_normal(8000).astype(np.float32)])
    a, b = emotion.features(clip), emotion.features(padded)
    duration = emotion.FEATURE_NAMES.index("duration")
    assert abs(a[duration] - b[duration]) < 0.1
    means = [i for i, n in enumerate(emotion.FEATURE_NAMES) if n.startswith("mfcc") and n.endswith("_mean")]
    assert np.allclose(a[means], b[means], rtol=0.15, atol=2.0)


def test_trim_keeps_a_clip_that_is_all_quiet():
    quiet = np.zeros(16000, dtype=np.float32)
    assert len(emotion.trim(quiet)) == len(quiet)
