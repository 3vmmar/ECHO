"""Train, freeze and evaluate the vocal-style classifier (cross-lingual design, decision of 2026-12-05).

Systems
- V-MFCC     MFCC and prosody features + SVM (the proposal's classifier), trained on
             English training speakers.
- V-W        Frozen Whisper Small encoder features + SVM, trained on English
             training speakers. The encoder layer is chosen on validation.
- V-MFCC+EG  V-MFCC's frozen settings, retrained on the English training speakers
- V-W+EG     (V-W's settings likewise) plus one Egyptian speaker, and tested on the
             other (leave one Egyptian speaker out). The Egyptian clips are weighted
             so both languages count equally in training.
Settings are chosen on English validation speakers only. Egyptian speakers and
English test speakers are evaluation only.

Steps, each run once
    python scripts/10_train_emotion.py            select on validation; saves models and
                                                  logs/runs/emotion_selection.json
    python scripts/10_train_emotion.py --freeze   writes configs/frozen_emotion.json (commit first)
    python scripts/10_train_emotion.py --test     scores the test speakers once; writes
                                                  results/tables/emotion_evaluation.json
Features are cached in ECHO_DATA/emotion/ (features_mfcc_trimmed.npz, features_whisper_small_trimmed.npz);
every clip is trimmed of leading and trailing silence first (emotion.trim).
The Whisper encoder runs on the GPU when there is one (float32); MFCC and prosody features
run on every CPU core.
"""

import argparse
import json
import shutil
import sys
from pathlib import Path

import joblib
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo import corpus, emotion, paths, records  # noqa: E402
from echo.audio import load  # noqa: E402

SEED = 42
TARGET_MACRO_F1 = 0.55     # proposal: macro-F1 on held-out speakers
SYSTEMS = {
    "V-MFCC": "MFCC and prosody + SVM, English training speakers",
    "V-W": "Whisper Small encoder (frozen) + SVM, English training speakers",
    "V-MFCC+EG": "V-MFCC settings, English + the other Egyptian speaker, language-balanced weights",
    "V-W+EG": "V-W settings, English + the other Egyptian speaker, language-balanced weights",
}
MODEL_DIR = paths.CHECKPOINTS_DIR / "emotion"
APP_MODEL = paths.CHECKPOINTS_DIR / "emotion_svm.joblib"
SELECTION = paths.RUNS_DIR / "emotion_selection.json"
FROZEN = corpus.emotion_frozen_file()
RESULTS = paths.TABLES_DIR / "emotion_evaluation.json"
PREDICTIONS = paths.PREDICTIONS_DIR / "emotion_test.json"
# "_trimmed": features of clips without leading and trailing silence (decision of 2026-12-06)
CACHE = {"mfcc": paths.EMOTION_DIR / "features_mfcc_trimmed.npz",
         "whisper": paths.EMOTION_DIR / "features_whisper_small_trimmed.npz"}
_encoder = None


def _read_cache(kind):
    if CACHE[kind].exists():
        data = np.load(CACHE[kind], allow_pickle=False)
        return dict(zip(data["ids"].tolist(), data["X"]))
    return {}


def _write_cache(kind, cache):
    CACHE[kind].parent.mkdir(parents=True, exist_ok=True)
    ids = sorted(cache)
    tmp = CACHE[kind].with_suffix(".tmp.npz")
    np.savez(tmp, ids=np.array(ids), X=np.stack([cache[i] for i in ids]))
    tmp.replace(CACHE[kind])


def matrix(clips, kind):
    """Feature matrix for the clips, computing and caching only the missing ones."""
    global _encoder
    cache = _read_cache(kind)
    new = [c for c in clips if c["clip_id"] not in cache]
    for start in range(0, len(new), 512):
        chunk = new[start:start + 512]
        audios = [load(c["wav_path"]) for c in chunk]
        if kind == "mfcc":   # librosa's pitch tracker is CPU-only: one clip per core
            values = joblib.Parallel(n_jobs=-1)(joblib.delayed(emotion.features)(a) for a in audios)
        else:
            _encoder = _encoder or emotion.WhisperEncoder()
            values = list(_encoder.embed(audios))
        cache.update({c["clip_id"]: v for c, v in zip(chunk, values)})
        _write_cache(kind, cache)
        print(f"{kind} features {start + len(chunk)}/{len(new)}", flush=True)
    return np.stack([cache[c["clip_id"]] for c in clips])


def labels(clips):
    return [c["intended_style"] for c in clips]


def whisper_info():
    global _encoder
    _encoder = _encoder or emotion.WhisperEncoder()
    return _encoder.info


def select():
    for f in (SELECTION, MODEL_DIR / "V-MFCC.joblib", MODEL_DIR / "V-W.joblib", APP_MODEL):
        if f.exists():
            sys.exit(f"STOP: {f} already exists. Selection runs once.")
    tr, va = corpus.english_emotion_clips("train"), corpus.english_emotion_clips("val")
    ytr, yva = labels(tr), labels(va)
    print(f"English training: {len(tr)} clips, {len({c['speaker_id'] for c in tr})} speakers; "
          f"validation: {len(va)} clips, {len({c['speaker_id'] for c in va})} speakers")

    mfcc = emotion.train(matrix(tr, "mfcc"), ytr, matrix(va, "mfcc"), yva, seed=SEED)
    print(f"V-MFCC: {mfcc['params']}, validation macro-F1 {mfcc['val_macro_f1']:.3f}")

    Wtr, Wva = matrix(tr, "whisper"), matrix(va, "whisper")
    layers = []
    for li, layer in enumerate(emotion.WHISPER_LAYERS):
        m = emotion.train(Wtr[:, li], ytr, Wva[:, li], yva, seed=SEED)
        layers.append((layer, m))
        print(f"V-W layer {layer}: {m['params']}, validation macro-F1 {m['val_macro_f1']:.3f}")
    layer, whisper = max(layers, key=lambda lm: lm[1]["val_macro_f1"])   # the earliest of equal scores
    whisper["features"] = {"kind": "whisper", **{k: v for k, v in whisper_info().items() if k != "layers"},
                           "layer": layer}
    whisper["feature_names"] = None

    models = {"V-MFCC": mfcc, "V-W": whisper}
    deployed = max(models, key=lambda s: models[s]["val_macro_f1"])
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for name, m in models.items():
        with open(MODEL_DIR / f"{name}.joblib", "xb") as f:
            joblib.dump({**m, "train_y": ytr}, f)
    shutil.copyfile(MODEL_DIR / f"{deployed}.joblib", APP_MODEL)

    val_reports = {"V-MFCC": emotion.evaluate(mfcc, matrix(va, "mfcc"), yva, train_y=ytr, seed=SEED),
                   "V-W": emotion.evaluate(whisper, Wva[:, list(emotion.WHISPER_LAYERS).index(layer)], yva,
                                           train_y=ytr, seed=SEED)}
    records.write_once(SELECTION, {
        "systems": SYSTEMS, "seed": SEED, "deployed_in_app": deployed,
        "selected": {name: {"params": m["params"], "features": m["features"], "val_macro_f1": m["val_macro_f1"],
                            "grid": m["grid"], "validation": val_reports[name]} for name, m in models.items()},
        "whisper_layers": {str(lay): {"params": m["params"], "val_macro_f1": m["val_macro_f1"]} for lay, m in layers},
        "train": {"clips": len(tr), "speakers": len({c["speaker_id"] for c in tr})},
        "val": {"clips": len(va), "speakers": len({c["speaker_id"] for c in va})},
        "environment": records.snapshot()})
    records.log_run({"kind": "emotion", "step": "select", "status": "ok", "deployed": deployed,
                     **{f"{n}_val_macro_f1": m["val_macro_f1"] for n, m in models.items()}})
    print(f"Selected. V-W uses encoder layer {layer}. The app uses {deployed}. Next: commit, then --freeze.")


def _egyptian_rows():
    path = paths.MANIFEST_DIR / "emotion_manifest.csv"
    if not path.exists():
        return []
    import csv
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [r for r in csv.DictReader(f) if r["status"] == "ok"]


def freeze():
    if FROZEN.exists():
        sys.exit(f"STOP: {FROZEN} already exists.")
    if not SELECTION.exists():
        sys.exit("STOP: run the selection first (no --freeze).")
    commit = records.snapshot()["git_commit"]
    if commit is None or commit.endswith("-dirty"):
        sys.exit(f"STOP: commit the code first (git state {commit}).")
    rows = _egyptian_rows()
    speakers = sorted({r["speaker_id"] for r in rows})
    if not speakers:
        sys.exit("STOP: no Egyptian vocal-style clips registered (scripts/03h_cut_emotion.py).")
    manifests = {name: records.file_hash(paths.MANIFEST_DIR / name)
                 for name in ("english_emotion_manifest.csv", "emotion_manifest.csv")}
    records.write_once(FROZEN, {
        "git_commit": commit, "systems": SYSTEMS, "target_macro_f1": TARGET_MACRO_F1,
        "selection_sha256": records.file_hash(SELECTION),
        "models_sha256": {n: records.file_hash(MODEL_DIR / f"{n}.joblib") for n in ("V-MFCC", "V-W")},
        "manifests_sha256": manifests,
        "split_sha256": records.file_hash(paths.CONFIG_DIR / "split_english_emotion.json"),
        "egyptian_speakers": {s: sum(r["speaker_id"] == s for r in rows) for s in speakers},
        "egyptian_weighting": "language-balanced: Egyptian clips weighted n_english / n_egyptian"})
    print(f"Frozen at {commit} with Egyptian speakers {speakers}. Commit configs/frozen_emotion.json, "
          f"then --test once.")


def test():
    if RESULTS.exists() or PREDICTIONS.exists():
        sys.exit("STOP: the vocal-style test results already exist. The test set is scored once.")
    frozen = json.loads(FROZEN.read_text(encoding="utf-8")) if FROZEN.exists() else None
    if frozen is None:
        sys.exit("STOP: freeze first (--freeze).")
    checks = {"selection": (records.file_hash(SELECTION), frozen["selection_sha256"]),
              **{f"model {n}": (records.file_hash(MODEL_DIR / f"{n}.joblib"), h)
                 for n, h in frozen["models_sha256"].items()},
              **{f"manifest {n}": (records.file_hash(paths.MANIFEST_DIR / n), h)
                 for n, h in frozen["manifests_sha256"].items()}}
    changed = [k for k, (now, then) in checks.items() if now != then]
    if changed:
        sys.exit(f"STOP: changed since the freeze: {changed}")
    models = {n: joblib.load(MODEL_DIR / f"{n}.joblib") for n in ("V-MFCC", "V-W")}
    li = list(emotion.WHISPER_LAYERS).index(models["V-W"]["features"]["layer"])
    ytr_clips = corpus.english_emotion_clips("train")
    ytr = labels(ytr_clips)
    feats = {"V-MFCC": lambda clips: matrix(clips, "mfcc"), "V-W": lambda clips: matrix(clips, "whisper")[:, li]}

    report = {"frozen_commit": frozen["git_commit"], "systems": SYSTEMS, "target_macro_f1": TARGET_MACRO_F1,
              "english_test": {}, "egyptian": {}, "comparisons": [], "environment": records.snapshot()}
    preds = {"english_test": {}, "egyptian": {}}

    en = corpus.english_emotion_clips("test")
    yen, gen = labels(en), [c["speaker_id"] for c in en]
    for n in ("V-MFCC", "V-W"):
        X = feats[n](en)
        r = emotion.evaluate(models[n], X, yen, train_y=ytr, seed=SEED)
        p = models[n]["pipeline"].predict(X)
        r["bootstrap"] = emotion.bootstrap(yen, p, gen, seed=SEED)
        r["per_dataset"] = {d: emotion._macro_f1([y for y, c in zip(yen, en) if c["dataset"] == d],
                                                 [q for q, c in zip(p, en) if c["dataset"] == d])
                            for d in sorted({c["dataset"] for c in en})}
        report["english_test"][n], preds["english_test"][n] = r, p
    report["english_test"]["clips"], report["english_test"]["speakers"] = len(en), len(set(gen))

    eg = corpus.emotion_clips("test")
    yeg, geg = labels(eg), [c["speaker_id"] for c in eg]
    for n in ("V-MFCC", "V-W"):
        preds["egyptian"][n] = models[n]["pipeline"].predict(feats[n](eg))
    speakers = sorted(set(geg))
    styles_of = {s: [t for t in emotion.STYLES if any(y == t and g == s for y, g in zip(yeg, geg))] for s in speakers}
    if len(speakers) >= 2:
        for n in ("V-MFCC", "V-W"):
            Xen, Xeg = feats[n](ytr_clips), feats[n](eg)
            p = np.empty(len(eg), dtype=object)
            for s in speakers:
                held = np.array([g == s for g in geg])
                n_other = int((~held).sum())
                X = np.concatenate([Xen, Xeg[~held]])
                y = ytr + [y for y, h in zip(yeg, held) if not h]
                w = np.concatenate([np.ones(len(Xen)), np.full(n_other, len(Xen) / n_other)])
                pipe = emotion.fit(models[n]["params"], X, y, seed=SEED, sample_weight=w)
                p[held] = pipe.predict(Xeg[held])
            preds["egyptian"][f"{n}+EG"] = p
    for n, p in preds["egyptian"].items():
        r = emotion.evaluate({"pipeline": _Fixed(p)}, np.zeros((len(eg), 1)), yeg, train_y=ytr, seed=SEED)
        r["bootstrap"] = emotion.bootstrap(yeg, p, geg, seed=SEED)
        r["per_speaker"] = {s: emotion._macro_f1([y for y, g in zip(yeg, geg) if g == s],
                                                 [q for q, g in zip(p, geg) if g == s], labels=styles_of[s])
                            for s in speakers}   # over the styles each speaker recorded
        r["meets_target"] = bool(r["svm"]["macro_f1"] >= TARGET_MACRO_F1)
        report["egyptian"][n] = r
    report["egyptian"]["clips"], report["egyptian"]["speakers"] = len(eg), speakers
    report["egyptian_styles_per_speaker"] = styles_of

    pairs = [("egyptian", "V-MFCC", "V-W"), ("egyptian", "V-MFCC", "V-MFCC+EG"), ("egyptian", "V-W", "V-W+EG"),
             ("english_test", "V-MFCC", "V-W")]
    for part, a, b in pairs:
        if a in preds[part] and b in preds[part]:
            y, g = (yeg, geg) if part == "egyptian" else (yen, gen)
            report["comparisons"].append({"set": part, "base": a, "other": b,
                                          **emotion.paired_bootstrap(y, preds[part][a], preds[part][b], g, seed=SEED)})
    records.write_once(RESULTS, report)
    records.write_once(PREDICTIONS, {part: {n: dict(zip([c["clip_id"] for c in (eg if part == "egyptian" else en)],
                                                        map(str, p))) for n, p in d.items()}
                                     for part, d in preds.items()})
    records.log_run({"kind": "emotion", "step": "test", "status": "ok",
                     **{f"egyptian_{n}_macro_f1": r["svm"]["macro_f1"] for n, r in report["egyptian"].items()
                        if isinstance(r, dict)}})
    for n, r in report["egyptian"].items():
        if isinstance(r, dict):
            b = r["bootstrap"]
            print(f"Egyptian {n}: macro-F1 {b['macro_f1']:.3f} [{b['ci_low']:.3f}, {b['ci_high']:.3f}] "
                  f"(dummy {r['dummy']['macro_f1']:.3f}, target {TARGET_MACRO_F1})")


class _Fixed:
    """Wraps predictions already made, so evaluate() can score them."""

    def __init__(self, pred):
        self.pred = np.asarray(pred)

    def predict(self, X):
        return self.pred


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--test", action="store_true")
    args = ap.parse_args()
    step = "freeze" if args.freeze else "test" if args.test else "select"
    try:
        {"select": select, "freeze": freeze, "test": test}[step]()
    except BaseException as e:
        if not isinstance(e, SystemExit):
            records.log_run({"kind": "emotion", "step": step, "status": "failed", "error": f"{type(e).__name__}: {e}"})
        raise
