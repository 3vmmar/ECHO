"""Train one LoRA configuration from configs/lora/ on the training speakers.

Selects the checkpoint by validation strict WER with early stopping, saves it
to ECHO_DATA/checkpoints/<config name>/best and writes the run summary to
logs/runs/<config name>.json. Every run is appended to logs/runs/runs.jsonl,
including failures. Refuses to reuse a config name that already has a
checkpoint folder; copy the config under a new name to train again.

Usage: python scripts/07_train_lora.py s_r16_attn
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo import corpus, lora, paths, records  # noqa: E402

if len(sys.argv) != 2:
    sys.exit(__doc__)
config = lora.load_config(paths.LORA_CONFIG_DIR / f"{sys.argv[1]}.json")
out_dir = paths.CHECKPOINTS_DIR / config["name"]
summary_file = paths.RUNS_DIR / f"{config['name']}.json"
if out_dir.exists() or summary_file.exists():
    sys.exit(f"STOP: run {config['name']} already exists. Copy the config under a new name.")

run = {"kind": "lora", "name": config["name"], "config": config}
try:
    train_clips = corpus.diary_clips("train", sources=(*corpus.DEFAULT_SOURCES, *config["extra_sources"]))
    val_clips = corpus.diary_clips("val")
    by_source = {s: sum(c["source"] == s for c in train_clips) for s in (*corpus.DEFAULT_SOURCES, *config["extra_sources"])}
    print(f"{config['name']}: training clips by source {by_source}, {len(val_clips)} validation clips")
    run["training_clips_by_source"] = by_source
    result = lora.train(config, train_clips, val_clips, out_dir)
    summary = {**run, **result, "environment": records.snapshot()}
    records.write_once(summary_file, summary)
    records.log_run({**run, "status": "ok", "best_step": result["best_step"],
                     "best_val_wer": result["best_val_wer"], "full_val_wer": result["full_val_wer"],
                     "baseline_val_wer": result["baseline_val_wer"],
                     "peak_gpu_gb": result["peak_gpu_gb"], "peak_eval_gpu_gb": result["peak_eval_gpu_gb"],
                     "seconds": result["seconds"]})
    print(f"Best step {result['best_step']}: early-stopping WER {result['best_val_wer']:.2%} "
          f"(untrained {result['baseline_val_wer']:.2%}), full validation WER {result['full_val_wer']:.2%}. "
          f"Saved to {out_dir / 'best'}")
except BaseException as e:
    records.log_run({**run, "status": "failed", "error": f"{type(e).__name__}: {e}"})
    raise
