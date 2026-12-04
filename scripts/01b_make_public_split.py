"""Create configs/split_public.json: the MGB-3 programme split. Runs once.

MGB-3 has no speaker labels, so whole programmes are the unit: every segment of
a programme lands in one partition, and the programme ID (M + programme
number, for example M25 = cooking_25) is used as its speaker ID.

Within each genre the programmes are sorted by number and cut into three
contiguous blocks: train gets ceil(n / 2) programmes, and the rest is shared
between validation and test (test takes the extra one when the rest is odd).
Contiguous blocks keep consecutive episodes, which are likely the same show
and host, in one partition except at block edges. The order of the three
blocks inside each genre is shuffled with seed 42.

Reads ECHO_DATA/public/mgb3/import_report.csv (written by 03f) and counts the
kept minutes per programme. Stops if configs/split_public.json exists.

Usage: python scripts/01b_make_public_split.py
"""

import csv
import json
import math
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo import paths  # noqa: E402

SEED = 42
out = paths.CONFIG_DIR / "split_public.json"
if out.exists():
    sys.exit(f"STOP: {out} already exists and is never regenerated.")

report = paths.DATA_ROOT / "public" / "mgb3" / "import_report.csv"
minutes = defaultdict(float)
for row in csv.DictReader(open(report, encoding="utf-8")):
    m = re.match(r"([A-Za-z]+)_(\d+)_first_12min_part_\d+\.wav$", row["source_path"])
    if not m:
        sys.exit(f"STOP: unexpected MGB-3 file name {row['source_path']}.")
    key = (m[1], int(m[2]))
    minutes[key] += float(row["duration"]) / 60 if row["status"] == "ok" else 0.0

genres = defaultdict(list)
for genre, number in sorted(minutes):
    genres[genre].append(number)

rng = random.Random(SEED)
split = {"train": [], "val": [], "test": []}
for genre in sorted(genres):
    numbers = genres[genre]
    n_train = math.ceil(len(numbers) / 2)
    rest = len(numbers) - n_train
    sizes = {"train": n_train, "val": rest // 2, "test": rest - rest // 2}
    order = ["train", "val", "test"]
    rng.shuffle(order)
    start = 0
    for part in order:
        split[part] += [f"M{n:02d}" for n in numbers[start:start + sizes[part]]]
        start += sizes[part]

programmes = {f"M{n:02d}": f"{g}_{n}" for g, n in minutes}
data = {
    "seed": SEED,
    "unit": "MGB-3 programme (no speaker labels)",
    "method": "per genre, contiguous blocks by programme number, block order shuffled",
    "train": sorted(split["train"]), "val": sorted(split["val"]), "test": sorted(split["test"]),
    "programmes": dict(sorted(programmes.items())),
    "kept_minutes": {f"M{n:02d}": round(v, 2) for (g, n), v in sorted(minutes.items(), key=lambda x: x[0][1])},
}
out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
for part in ("train", "val", "test"):
    mins = sum(minutes[(programmes[p].rsplit("_", 1)[0], int(p[1:]))] for p in split[part])
    print(f"{part}: {len(split[part])} programmes, {mins / 60:.2f} h")
print(f"Wrote {out}")
