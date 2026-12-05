"""Systems added after the freeze: B2 (replacing System B) and Whisper Large-v3 Turbo.

configs/protocol.json and configs/frozen.json are never changed after the
freeze. The added systems are declared in configs/protocol_addendum.json and
use the frozen decoding settings. They follow the same rules as the main
experiment, with their own freeze:

1. On validation only: transcribe every B2 candidate and the Turbo baseline,
   train the Turbo LoRA and QLoRA runs.
2. scripts/08b_freeze_addendum.py fixes B2 (the candidate with the lowest
   validation strict WER) and the selected Turbo runs in
   configs/frozen_addendum.json, from a committed code state.
3. Only then may these systems be run on test (scripts/05_transcribe.py
   checks this), and scripts/09b_addendum_evaluation.py scores them once.

Interface
- FROZEN_FILE: configs/frozen_addendum.json.
- frozen(): its contents, or None.
- test_block_reason(system): None if system may be decoded on test, else why
  not. Frozen systems are governed by configs/frozen.json (echo.corpus).
- val_wer(system): strict WER of ECHO_DATA/predictions/<system>_val.json on
  the validation clips.
- b2_choice(wers): the B2 candidate with the lowest validation WER.
"""

import json

from echo import corpus, paths
from echo.asr import addendum, protocol
from echo.scoring import score

FROZEN_FILE = paths.CONFIG_DIR / "frozen_addendum.json"


def frozen():
    return json.loads(FROZEN_FILE.read_text(encoding="utf-8")) if FROZEN_FILE.exists() else None


def test_block_reason(system):
    if system in protocol()["systems"]:
        return None
    add = addendum() or {}
    if system not in add.get("systems", {}):
        return f"{system} is not a declared system"
    fr = frozen()
    if fr is None:
        return (f"{system} was added after the freeze: run scripts/08b_freeze_addendum.py "
                "before any test prediction")
    if system in add.get("b2_candidates", []) and system != fr["b2"]["system"]:
        return f"{system} is a B2 candidate that was not selected ({fr['b2']['system']} was)"
    return None


def val_wer(system):
    f = paths.PREDICTIONS_DIR / f"{system}_val.json"
    preds = json.loads(f.read_text(encoding="utf-8"))["predictions"]
    clips = [c for c in corpus.diary_clips("val") if c["reference"]]
    return score([c["reference"] for c in clips], [preds[c["clip_id"]] for c in clips]).wer


def b2_choice(wers):
    return min(sorted(wers), key=lambda s: wers[s])
