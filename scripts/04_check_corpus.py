"""Check the diary and emotion manifests against configs/split.json.

Prints every problem found by echo.corpus.check() and exits with a non-zero
code if there are any. Reads every partition for structure only; no reference
text is printed.

Usage: python scripts/04_check_corpus.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo.corpus import check  # noqa: E402

problems = check()
for p in problems:
    print(p)
print(f"{len(problems)} problem(s) found." if problems else "Corpus is consistent.")
sys.exit(1 if problems else 0)
