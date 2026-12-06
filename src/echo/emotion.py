"""Vocal-style classifier for acted clips: happy, sad, angry or neutral.

Interface
- STYLES: the four labels.
- trim(audio): the clip without leading and trailing silence. Both feature kinds
  trim first, so silence margins (none in CREMA-D, about 1 s in RAVDESS, the
  cutter's 0.3 s lead-in for Egyptian clips) do not change the features.
- features(audio): an MFCC and prosody feature vector (FEATURE_NAMES).
- WhisperEncoder(): the frozen Whisper Small encoder as a feature extractor.
  embed(audios) gives, for each clip, the mean and standard deviation over time
  of every layer in WHISPER_LAYERS, shape (clips, layers, 2 * 768).
- train(train_X, train_y, val_X, val_y, seed=42, sample_weight=None): a fitted
  model. The scaler and SVM are fit on training speakers only; the SVM settings
  are the grid point with the best validation macro-F1.
- fit(params, X, y, seed=42, sample_weight=None): a pipeline with fixed settings.
- predict(model, audio): a style label, using the model's feature kind.
- evaluate(model, X, y, train_y=None, seed=42): macro-F1, accuracy, per-class
  precision and recall and a confusion matrix, with a class-frequency dummy
  baseline.
- bootstrap(y, pred, groups) and paired_bootstrap(y, a, b, groups): 95%
  intervals for macro-F1 and for a difference in macro-F1, resampling clips
  within each group (speaker).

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

from echo.audio import SILENCE_TOP_DB

STYLES = ["happy", "sad", "angry", "neutral"]
N_MFCC = 13
SR = 16000

GRID = [{"kernel": "rbf", "C": c, "gamma": g}
        for c, g in itertools.product([0.1, 1, 10, 100], ["scale", 0.01, 0.001])]
GRID += [{"kernel": "linear", "C": c} for c in [0.01, 0.1, 1]]

WHISPER_MODEL = "openai/whisper-small"
WHISPER_LAYERS = (3, 6, 9, 12)   # encoder layers offered to validation; 0 would be the input embedding
WHISPER_FRAME_RATE = 50          # encoder frames per second of audio
WINDOW_SECONDS = 10.0            # encoder window: the first 10 s of Whisper's 30 s positions. Acted
                                 # clips are 1 to 6 s, so a 30 s window would be mostly padding and
                                 # three times slower. Longer audio is encoded in 10 s pieces.


def _stats(x):
    return [float(np.mean(x)), float(np.std(x))] if len(x) else [0.0, 0.0]


FEATURE_NAMES = (
    [f"mfcc{i}_{s}" for i in range(N_MFCC) for s in ("mean", "std")]
    + [f"dmfcc{i}_{s}" for i in range(N_MFCC) for s in ("mean", "std")]
    + ["f0_mean", "f0_std", "f0_min", "f0_max", "f0_range", "voiced_fraction",
       "rms_mean", "rms_std", "rms_max", "zcr_mean", "centroid_mean", "centroid_std",
       "duration"]
)


MIN_TRIMMED_S = 0.1   # keep the clip as it is if trimming would leave less than this


def trim(audio):
    """Drops leading and trailing silence, with the threshold the cutters use."""
    trimmed = librosa.effects.trim(audio, top_db=SILENCE_TOP_DB, frame_length=1024, hop_length=256)[0]
    return trimmed if len(trimmed) >= MIN_TRIMMED_S * SR else audio


def features(audio):
    audio = trim(audio)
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


class WhisperEncoder:
    """Frozen Whisper Small encoder over a WINDOW_SECONDS window, in float32 on the GPU
    when there is one (the GPU and CPU give the same features to rounding)."""

    def __init__(self, model=WHISPER_MODEL, device=None, revision=None):
        import torch
        from transformers import WhisperFeatureExtractor, WhisperModel
        self.torch = torch
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        device = self.device
        self.extractor = WhisperFeatureExtractor.from_pretrained(model, revision=revision)
        encoder = WhisperModel.from_pretrained(model, revision=revision, torch_dtype=torch.float32).get_encoder()
        positions = int(WINDOW_SECONDS * WHISPER_FRAME_RATE)
        table = torch.nn.Embedding(positions, encoder.embed_positions.embedding_dim)
        table.weight.data.copy_(encoder.embed_positions.weight.data[:positions])
        encoder.embed_positions = table
        encoder.config.max_source_positions = positions
        self.encoder = encoder.to(device).eval()
        self.info = {"model": model, "revision": revision or getattr(encoder.config, "_commit_hash", None),
                     "layers": list(WHISPER_LAYERS), "window_seconds": WINDOW_SECONDS, "device": self.device}

    def embed(self, audios, batch_size=16):
        window = int(WINDOW_SECONDS * SR)
        audios = [trim(a) for a in audios]
        pieces = [(i, a[s:s + window]) for i, a in enumerate(audios) for s in range(0, max(len(a), 1), window)]
        frames = [[[] for _ in WHISPER_LAYERS] for _ in audios]
        for b in range(0, len(pieces), batch_size):
            batch = pieces[b:b + batch_size]
            inputs = self.extractor([p for _, p in batch], sampling_rate=SR, return_tensors="pt",
                                    max_length=window)
            with self.torch.no_grad():
                hidden = self.encoder(inputs.input_features.to(self.device),
                                      output_hidden_states=True).hidden_states
            for j, (i, p) in enumerate(batch):
                n = max(2, int(np.ceil(len(p) / SR * WHISPER_FRAME_RATE)))  # frames covering the audio
                for li, k in enumerate(WHISPER_LAYERS):
                    frames[i][li].append(hidden[k][j, :n].cpu().numpy())
        out = []
        for per_layer in frames:
            stacked = [np.concatenate(f) for f in per_layer]
            out.append(np.stack([np.concatenate([f.mean(0), f.std(0)]) for f in stacked]))
        return np.stack(out).astype(np.float32)


_encoder = None


def _features_for(model, audio):
    kind = model.get("features", {"kind": "mfcc"})
    if kind["kind"] == "mfcc":
        return features(audio)
    global _encoder
    if _encoder is None:
        _encoder = WhisperEncoder(kind["model"], revision=kind.get("revision"))
    return _encoder.embed([audio])[0, list(WHISPER_LAYERS).index(kind["layer"])]


def _pipeline(params, seed):
    return make_pipeline(StandardScaler(), SVC(**params, class_weight="balanced", random_state=seed))


def fit(params, X, y, seed=42, sample_weight=None):
    pipe = _pipeline(params, seed)
    return pipe.fit(X, y) if sample_weight is None else pipe.fit(X, y, svc__sample_weight=sample_weight)


def _macro_f1(y, pred, labels=STYLES):
    return float(f1_score(y, pred, average="macro", labels=labels, zero_division=0))


def train(train_X, train_y, val_X, val_y, seed=42, sample_weight=None):
    grid = []
    for params in GRID:
        model = fit(params, train_X, train_y, seed, sample_weight)
        grid.append({"params": params, "val_macro_f1": _macro_f1(val_y, model.predict(val_X))})
    best = max(grid, key=lambda g: g["val_macro_f1"])  # the first of equal scores, in GRID order
    return {"pipeline": fit(best["params"], train_X, train_y, seed, sample_weight),
            "params": best["params"], "val_macro_f1": best["val_macro_f1"],
            "grid": grid, "feature_names": FEATURE_NAMES, "styles": STYLES,
            "features": {"kind": "mfcc"}}


def predict(model, audio):
    return model["pipeline"].predict(_features_for(model, audio)[None, :])[0]


def _report(y, pred):
    p, r, f, n = precision_recall_fscore_support(y, pred, labels=STYLES, zero_division=0)
    return {"macro_f1": _macro_f1(y, pred),
            "accuracy": float(np.mean(np.asarray(y) == np.asarray(pred))),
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


def _resample(groups, rng):
    groups = np.asarray(groups)
    return np.concatenate([rng.choice(np.flatnonzero(groups == g), size=int((groups == g).sum()))
                           for g in sorted(set(groups.tolist()))])


def bootstrap(y, pred, groups, n=2000, seed=42):
    """95% interval for macro-F1. Clips are resampled with replacement within each
    group (speaker), so every resample keeps each speaker's number of clips."""
    y, pred, rng = np.asarray(y), np.asarray(pred), np.random.default_rng(seed)
    values = [_macro_f1(y[i], pred[i]) for i in (_resample(groups, rng) for _ in range(n))]
    return {"macro_f1": _macro_f1(y, pred), "ci_low": float(np.percentile(values, 2.5)),
            "ci_high": float(np.percentile(values, 97.5)), "resamples": n}


def paired_bootstrap(y, pred_a, pred_b, groups, n=2000, seed=42):
    """Macro-F1 of b minus macro-F1 of a, with a 95% interval from shared resamples."""
    y, a, b, rng = np.asarray(y), np.asarray(pred_a), np.asarray(pred_b), np.random.default_rng(seed)
    diffs = [_macro_f1(y[i], b[i]) - _macro_f1(y[i], a[i])
             for i in (_resample(groups, rng) for _ in range(n))]
    return {"difference": _macro_f1(y, b) - _macro_f1(y, a), "ci_low": float(np.percentile(diffs, 2.5)),
            "ci_high": float(np.percentile(diffs, 97.5)), "resamples": n}
