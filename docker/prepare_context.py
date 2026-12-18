"""Assemble the Docker build context for the graded container in build/submission/.

The context is an explicit allowlist. It holds the app, the code it imports, the frozen configs,
results and run logs it shows, and these bundled assets:

- hf/hub: openai/whisper-large-v3-turbo (the C-T base) and openai/whisper-small (the vocal-style
  encoder), only the revisions the frozen configs name, in the Hugging Face cache layout.
- assets/checkpoints: the frozen C-T adapter (t_r16_all/best) and emotion_svm.joblib.
- assets/manifests: the validation rows of the diary manifest (public MGB-3 programmes only, the
  only source in validation) and their reference transcripts, so the About page draws the same
  eight clips with the same seed as on the laptop.
- assets/clips: those eight validation clips, and nothing else.
- assets/predictions: A's validation drafts for those clips and C-T_val_about.json.

Nothing else from ECHO_DATA is copied: no consent records, diary entries, study logs, private
clips, test audio or test predictions.

Usage (from C:\\ECHO, project environment active):
    python docker/prepare_context.py
"""

import csv
import json
import random
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from echo import corpus, paths  # noqa: E402

OUT = REPO / "build" / "submission"
HUB = Path.home() / ".cache" / "huggingface" / "hub"
APP_SYSTEM = "C-T"
SAMPLE_CLIPS, SAMPLE_SEED = 8, 42  # as in app/app.py
MODEL_FILES = ("added_tokens.json", "config.json", "generation_config.json", "merges.txt", "model.safetensors",
               "normalizer.json", "preprocessor_config.json", "special_tokens_map.json", "tokenizer.json",
               "tokenizer_config.json", "vocab.json")


def copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    else:
        shutil.copy2(src, dst)


def copy_model(repo_id, revision):
    folder = HUB / f"models--{repo_id.replace('/', '--')}"
    snap = folder / "snapshots" / revision
    if not snap.is_dir():
        sys.exit(f"STOP: {repo_id} revision {revision} is not in {HUB}")
    dst = OUT / "hf" / "hub" / folder.name
    for name in MODEL_FILES:
        if (snap / name).exists():
            copy(snap / name, dst / "snapshots" / revision / name)
    (dst / "refs").mkdir(parents=True, exist_ok=True)
    (dst / "refs" / "main").write_text(revision, encoding="utf-8")
    print(f"  {repo_id}@{revision[:8]}")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    print("Code, configs, results and run logs")
    for rel in ("app", "src", "configs", "results/tables", "results/figures"):
        copy(REPO / rel, OUT / rel)
    for f in sorted((REPO / "logs" / "runs").glob("*.json")):
        copy(f, OUT / "logs" / "runs" / f.name)
    for f in ("Dockerfile", "requirements-container.txt", ".dockerignore"):
        copy(REPO / "docker" / f, OUT / f)

    print("Models")
    protocol = json.loads((REPO / "configs" / "protocol_addendum.json").read_text(encoding="utf-8"))
    spec = protocol["systems"][APP_SYSTEM]
    copy_model(spec["model"], spec["revision"])
    import joblib
    emotion_file = paths.CHECKPOINTS_DIR / "emotion_svm.joblib"
    kind = joblib.load(emotion_file)["features"]
    copy_model(kind["model"], kind["revision"])

    print("Adapter and vocal-style model")
    frozen = json.loads((REPO / "configs" / "frozen_addendum.json").read_text(encoding="utf-8"))["selected"][APP_SYSTEM]
    assets = OUT / "assets"
    copy(paths.CHECKPOINTS_DIR / frozen["run"] / "best", assets / "checkpoints" / frozen["run"] / "best")
    copy(emotion_file, assets / "checkpoints" / "emotion_svm.joblib")

    print("About page validation clips")
    val = corpus.diary_clips("val")
    if any(c["source"] != "public" for c in val):
        sys.exit("STOP: validation holds a non-public clip; review before bundling")
    pool = sorted((c for c in val if 6 <= c["duration"] <= 15), key=lambda c: c["clip_id"])
    picked = random.Random(SAMPLE_SEED).sample(pool, min(SAMPLE_CLIPS, len(pool)))
    ids = {c["clip_id"] for c in picked}
    val_ids = {c["clip_id"] for c in val}

    def subset(name, keep):
        src = paths.MANIFEST_DIR / name
        with open(src, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = [r for r in reader if keep(r)]
            fields = reader.fieldnames
        dst = assets / "manifests" / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        with open(dst, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
        return rows

    rows = subset("diary_manifest.csv", lambda r: r["partition"] == "val" and r["status"] == "ok"
                  and corpus.source(r["speaker_id"]) == "public")
    subset("transcripts.csv", lambda r: r["clip_id"] in val_ids)
    for r in rows:
        if r["clip_id"] in ids:
            copy(paths.DATA_ROOT / r["wav_path"], assets / r["wav_path"])

    a_val = json.loads((paths.PREDICTIONS_DIR / "A_val.json").read_text(encoding="utf-8"))
    a_val["predictions"] = {k: v for k, v in a_val["predictions"].items() if k in ids}
    a_val["meta"]["bundled_subset"] = "About page clips only"
    out = assets / "predictions" / "A_val.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(a_val, ensure_ascii=False, indent=1), encoding="utf-8")
    about = paths.PREDICTIONS_DIR / f"{APP_SYSTEM}_val_about.json"
    saved = json.loads(about.read_text(encoding="utf-8"))
    missing = ids - set(saved["predictions"])
    if missing:
        sys.exit(f"STOP: {about.name} lacks {sorted(missing)}")
    copy(about, assets / "predictions" / about.name)
    print(f"  {len(ids)} clips, {len(rows)} validation manifest rows")

    total = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
    print(f"Build context: {OUT} ({total / 1e9:.2f} GB)")


if __name__ == "__main__":
    main()
