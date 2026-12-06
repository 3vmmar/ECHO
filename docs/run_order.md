# Run order

The whole experiment runs from the notebooks: open each one in order and use **Run all**. A notebook skips steps that are already done, so it can be stopped and started again. Set the working folder to `C:\ECHO` or `C:\ECHO\notebooks`; data is read from `C:\ECHO_DATA`.

Rules that hold throughout:

- Test programmes are read only in notebook 04, after the freeze. `echo.corpus` refuses the test partition before that.
- Predictions, runs, `configs/split.json`, `configs/split_public.json`, the freeze and the final evaluation are never overwritten.

## Already done

- [x] Project recordings registered: S02 (natural speech), R01 and R02 (read speech)
- [x] MGB-3 downloaded, cleaned and split by programme (`01b_make_public_split.py`, `03f_import_public.py`)
- [x] Corpus check passes (`python scripts/04_check_corpus.py`)

## 1. Notebooks 00 to 02

- [ ] `00_corpus_overview`, `01_scoring_tools`, `02_pilot`: minutes each

## 2. Notebook 03: baselines, training, selection, freeze

- [ ] Run all. Validation baselines A, B, A-M, then the 10 LoRA and QLoRA runs in the fixed order, then selection. Many hours; leave it running.
- [ ] Before the freeze, commit the code (`src`, `scripts`, `configs`, `app`, `tests`). If the code is not committed, the freeze step stops with a message; commit and run the last cell again.
- [ ] After the freeze, commit `configs/frozen.json`.

## 3. Notebook 04: final evaluation, once

- [ ] Run all. Test predictions for every system, then `results/tables/final_evaluation.json`, tables and figures in `results/figures/`.

## 4. Notebook 07: addendum (B2 and Whisper Large-v3 Turbo)

Systems added after the freeze (`configs/protocol_addendum.json`). The frozen results are not changed.

- [ ] Run all up to the freeze: validation predictions for the B2 candidates and A-T, then the Turbo LoRA and QLoRA runs.
- [ ] Commit the code; the addendum freeze (`08b_freeze_addendum.py`) needs a committed state. Then commit `configs/frozen_addendum.json`.
- [ ] Run the test section once: `results/tables/addendum_evaluation.json`.

## 5. Notebooks 05 and 06

- [ ] `05_vocal_style_classifier`: imports RAVDESS and CREMA-D once, cuts the Egyptian recordings in `C:/ECHO_DATA/raw/emotion/<speaker>/`, selects on English validation speakers, then (after listening to the Egyptian clips and committing) freezes and tests once. The Whisper features run on the GPU, so run it when no ASR training is using the GPU.
- [ ] `06_usability_study`: needs participants and the app (`python app/app.py --system C --adapter <frozen adapter dir>`).

## 6. Report and presentation

Written after the results, from `results/tables/` and `results/figures/`.

## Adding data later

- Natural-speech speaker `S##`: `python scripts/03_convert_audio.py <file> S##`, transcribe, then `python scripts/03b_register_clips.py <clip folder> S## --annotator <initials>`.
- Reader `R##`: `python scripts/03d_cut_read_script.py <file> SC## D#`, check the flagged lines, then register with `--annotator script --environment read`.
- Add data only before the freeze; after it, data changes need a new, documented run.
