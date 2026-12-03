"""Vocal-style classifier for acted clips: happy, sad, angry or neutral.

Interface
- STYLES: the four labels.
- features(audio): an MFCC and prosody feature vector (FEATURE_NAMES).
- train(train_X, train_y, val_X, val_y, seed=42): a fitted model. The scaler
  and SVM are fit on training speakers only; the SVM settings are the grid
  point with the best validation macro-F1.
- predict(model, audio): a style label.
- evaluate(model, X, y, seed=42): macro-F1, per-class precision and recall and
  a confusion matrix, with a class-frequency dummy baseline.

The label describes expressed vocal style, never the speaker's feelings.
"""

import itertools

import librosa
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.metrics import confusion_matrix, f1_score, precision_recall_fscore_support
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

STYLES = ["happy", "sad", "angry", "neutral"]
N_MFCC = 13
SR = 16000

GRID = [{"kernel": "rbf", "C": c, "gamma": g}
        for c, g in itertools.product([0.1, 1, 10, 100], ["scale", 0.01, 0.001])]
GRID += [{"kernel": "linear", "C": c} for c in [0.01, 0.1, 1]]


def _stats(x):
    return [float(np.mean(x)), float(np.std(x))] if len(x) else [0.0, 0.0]


FEATURE_NAMES = (
    [f"mfcc{i}_{s}" for i in range(N_MFCC) for s in ("mean", "std")]
    + [f"dmfcc{i}_{s}" for i in range(N_MFCC) for s in ("mean", "std")]
    + ["f0_mean", "f0_std", "f0_min", "f0_max", "f0_range", "voiced_fraction",
       "rms_mean", "rms_std", "rms_max", "zcr_mean", "centroid_mean", "centroid_std",
       "duration"]
)


def features(audio):
    mfcc = librosa.feature.mfcc(y=audio, sr=SR, n_mfcc=N_MFCC)
    delta = librosa.feature.delta(mfcc)
    out = []
    for m in mfcc:
        out += _stats(m)
    for d in delta:
        out += _stats(d)
    f0, voiced, _ = librosa.pyin(audio, fmin=65, fmax=600, sr=SR, frame_length=1024)
    f0 = np.log(f0[voiced & ~np.isnan(f0)]) if voiced.any() else np.array([])
    if len(f0):
        out += [float(f0.mean()), float(f0.std()), float(f0.min()), float(f0.max()),
                float(f0.max() - f0.min())]
    else:
        out += [0.0] * 5
    out.append(float(voiced.mean()))
    rms = librosa.feature.rms(y=audio)[0]
    out += _stats(rms) + [float(rms.max())]
    out.append(float(librosa.feature.zero_crossing_rate(audio)[0].mean()))
    out += _stats(librosa.feature.spectral_centroid(y=audio, sr=SR)[0])
    out.append(len(audio) / SR)
    return np.array(out, dtype=np.float64)


def _pipeline(params, seed):
    return make_pipeline(StandardScaler(), SVC(**params, class_weight="balanced", random_state=seed))


def train(train_X, train_y, val_X, val_y, seed=42):
    grid = []
    for params in GRID:
        model = _pipeline(params, seed).fit(train_X, train_y)
        grid.append({"params": params,
                     "val_macro_f1": f1_score(val_y, model.predict(val_X), average="macro",
                                              labels=STYLES, zero_division=0)})
    best = max(grid, key=lambda g: g["val_macro_f1"])
    model = _pipeline(best["params"], seed).fit(train_X, train_y)
    return {"pipeline": model, "params": best["params"], "val_macro_f1": best["val_macro_f1"],
            "grid": grid, "feature_names": FEATURE_NAMES, "styles": STYLES}


def predict(model, audio):
    return model["pipeline"].predict(features(audio)[None, :])[0]


def _report(y, pred):
    p, r, f, n = precision_recall_fscore_support(y, pred, labels=STYLES, zero_division=0)
    return {"macro_f1": float(f1_score(y, pred, average="macro", labels=STYLES, zero_division=0)),
            "per_class": {s: {"precision": float(p[i]), "recall": float(r[i]), "f1": float(f[i]),
                              "support": int(n[i])} for i, s in enumerate(STYLES)},
            "confusion_matrix": confusion_matrix(y, pred, labels=STYLES).tolist(),
            "labels": STYLES}


def evaluate(model, X, y, train_y=None, seed=42):
    """Scores on (X, y); the dummy baseline draws labels by training class frequency."""
    dummy = DummyClassifier(strategy="stratified", random_state=seed)
    dummy.fit(np.zeros((len(train_y if train_y is not None else y), 1)),
              train_y if train_y is not None else y)
    return {"svm": _report(y, model["pipeline"].predict(X)),
            "dummy": _report(y, dummy.predict(np.zeros((len(y), 1))))}
