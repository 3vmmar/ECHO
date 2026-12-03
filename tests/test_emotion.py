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
