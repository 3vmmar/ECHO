"""Train and evaluate the vocal-style classifier.

Without --test: extracts features (cached in ECHO_DATA/emotion/features.npz),
fits the scaler and SVM on training speakers, chooses settings on validation
speakers and saves the model to ECHO_DATA/checkpoints/emotion_svm.joblib and
the selection to logs/runs/emotion_selection.json, both once.

With --test: scores the saved model on the test speakers once and writes
results/tables/emotion_test.json. The test partition stays locked until
configs/frozen.json exists.

Usage:
    python scripts/10_train_emotion.py
    python scripts/10_train_emotion.py --test
"""

import argparse
import sys
from pathlib import Path

import joblib
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo import corpus, emotion, paths, records  # noqa: E402
from echo.audio import load  # noqa: E402

SEED = 42
ap = argparse.ArgumentParser()
ap.add_argument("--test", action="store_true")
args = ap.parse_args()

cache_file = paths.EMOTION_DIR / "features.npz"
model_file = paths.CHECKPOINTS_DIR / "emotion_svm.joblib"
selection_file = paths.RUNS_DIR / "emotion_selection.json"
test_file = paths.TABLES_DIR / "emotion_test.json"


def load_cache():
    if cache_file.exists():
        data = np.load(cache_file, allow_pickle=False)
        return dict(zip(data["ids"].tolist(), data["X"]))
    return {}


def matrix(clips, cache):
    new = [c for c in clips if c["clip_id"] not in cache]
    for i, c in enumerate(new, 1):
        cache[c["clip_id"]] = emotion.features(load(c["wav_path"]))
        print(f"features {i}/{len(new)}", end="\r")
    if new:
        ids = sorted(cache)
        np.savez(cache_file, ids=np.array(ids), X=np.stack([cache[i] for i in ids]))
    return np.stack([cache[c["clip_id"]] for c in clips]), [c["intended_style"] for c in clips]


cache = load_cache()
run = {"kind": "emotion", "test": args.test, "seed": SEED}
try:
    if not args.test:
        if model_file.exists():
            sys.exit(f"STOP: {model_file} already exists.")
        train_clips, val_clips = corpus.emotion_clips("train"), corpus.emotion_clips("val")
        Xtr, ytr = matrix(train_clips, cache)
        Xva, yva = matrix(val_clips, cache)
        model = emotion.train(Xtr, ytr, Xva, yva, seed=SEED)
        val_report = emotion.evaluate(model, Xva, yva, train_y=ytr, seed=SEED)
        records.write_once(selection_file, {
            "params": model["params"], "val_macro_f1": model["val_macro_f1"], "grid": model["grid"],
            "train_clips": len(ytr), "val_clips": len(yva), "validation": val_report,
            "environment": records.snapshot()})
        model_file.parent.mkdir(parents=True, exist_ok=True)
        with open(model_file, "xb") as f:
            joblib.dump({**model, "train_y": ytr}, f)
        records.log_run({**run, "status": "ok", "params": model["params"],
                         "val_macro_f1": model["val_macro_f1"]})
        print(f"\nSelected {model['params']}: validation macro-F1 {model['val_macro_f1']:.3f} "
              f"(dummy {val_report['dummy']['macro_f1']:.3f})")
    else:
        if test_file.exists():
            sys.exit(f"STOP: {test_file} already exists. The test set is scored once.")
        model = joblib.load(model_file)
        Xte, yte = matrix(corpus.emotion_clips("test"), cache)
        report = emotion.evaluate(model, Xte, yte, train_y=model["train_y"], seed=SEED)
        records.write_once(test_file, {"params": model["params"], "test_clips": len(yte), **report})
        records.log_run({**run, "status": "ok", "test_macro_f1": report["svm"]["macro_f1"]})
        print(f"\nTest macro-F1 {report['svm']['macro_f1']:.3f} "
              f"(dummy {report['dummy']['macro_f1']:.3f}, target 0.55)")
except BaseException as e:
    if not isinstance(e, SystemExit):
        records.log_run({**run, "status": "failed", "error": f"{type(e).__name__}: {e}"})
    raise
