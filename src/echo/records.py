"""Experiment records: write-once outputs, the run log and environment snapshots.

Interface
- write_once(path, data): write JSON (dict or list) or text and raise if the
  file already exists. Used for predictions, frozen configs and final results,
  so nothing saved is ever overwritten.
- log_run(record): append one JSON line to logs/runs/runs.jsonl for every
  training or inference run, including failed ones.
- snapshot(): Python, CUDA, GPU and package versions plus the git commit.
- set_seed(seed): seed Python, NumPy and PyTorch.
- file_hash(path), dir_hash(path): short SHA-256 fingerprints for freezing.
"""

import hashlib
import json
import platform
import random
import subprocess
import sys
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version

import numpy as np

from echo import paths

PACKAGES = ["torch", "transformers", "peft", "accelerate", "huggingface_hub",
            "librosa", "numpy", "soundfile"]


def write_once(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=1) if isinstance(data, (dict, list)) else data
    with open(path, "x", encoding="utf-8") as f:  # "x" raises FileExistsError
        f.write(text)


def log_run(record):
    paths.RUNS_DIR.mkdir(parents=True, exist_ok=True)
    line = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"), **record}
    with open(paths.RUNS_DIR / "runs.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")


def _pkg(name):
    try:
        return version(name)
    except PackageNotFoundError:
        return None


# What the frozen state protects. Notebooks (which save their outputs), logs,
# results and docs change while the pipeline runs and are not part of it.
CODE_PATHS = ("src", "scripts", "configs", "app", "tests", "pyproject.toml")


def _git_commit():
    try:
        out = subprocess.run(["git", "-C", str(paths.REPO_ROOT), "rev-parse", "HEAD"],
                             capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(paths.REPO_ROOT), "status", "--porcelain", "--", *CODE_PATHS],
                               capture_output=True, text=True, check=True).stdout.strip()
        return out + ("-dirty" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return None


def snapshot():
    import torch
    cuda = torch.cuda.is_available()
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "cuda": torch.version.cuda,
        "gpu": torch.cuda.get_device_name(0) if cuda else None,
        "packages": {p: _pkg(p) for p in PACKAGES},
        "git_commit": _git_commit(),
    }


def set_seed(seed):
    import torch
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def dir_hash(directory):
    """Hash of every file's relative path and bytes, in sorted order."""
    h = hashlib.sha256()
    for f in sorted(p for p in directory.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        h.update(f.relative_to(directory).as_posix().encode())
        h.update(f.read_bytes())
    return h.hexdigest()[:16]
