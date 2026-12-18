# ECHO

**An emotion-aware Egyptian Arabic voice diary built on dialect-adaptive speech recognition.**

ECHO is a DSAI 456 course project. A student records a short spoken diary entry (about 5 to 20 seconds), the app transcribes it, and the student can edit the transcript, replay the audio, save the entry and delete it. Everything runs locally.

The main task is accurate Egyptian Arabic transcription. A secondary classifier shows the expressed vocal style (happy, sad, angry or neutral), and optional text sentiment is shown separately. Neither output is a diagnosis or a measure of how the user actually feels.

> **Status: round 1 and the addendum evaluated.** The frozen round (A, B, C and the added Small and Medium systems) was trained, frozen and evaluated once on test (`results/tables/final_evaluation.json`). The addendum (notebook 07) added B2, Whisper Large-v3 Turbo and a second training round, chosen on validation, frozen separately and evaluated once (`results/tables/addendum_evaluation.json`). The repository contains no audio, transcripts, checkpoints or predictions.

## Research question

Does LoRA or QLoRA adaptation of Whisper improve transcription of Egyptian Arabic speech from sources the model has never heard, and how does it compare with an existing Egyptian Arabic recognizer? The study is a controlled domain-adaptation comparison, not a new architecture.

The proposal planned a 24-speaker natural-speech diary corpus for training, validation and test. Not enough natural speech could be collected, so on 2026-12-03 the team moved validation and test to held-out programmes of the public MGB-3 Egyptian broadcast corpus, split by whole programme. The project's own recordings stay in training. The test therefore measures Egyptian Arabic broadcast speech, not diary speech; see `docs/decisions.md`.

| System | Model | Training |
|---|---|---|
| A | [`openai/whisper-small`](https://huggingface.co/openai/whisper-small) | None |
| B | [`MAdel121/whisper-small-egyptian-arabic`](https://huggingface.co/MAdel121/whisper-small-egyptian-arabic) | Published weights duplicate A. Retained for the frozen comparison |
| C | `openai/whisper-small` + LoRA | Training partition |
| C-Q | `openai/whisper-small` + QLoRA (4-bit base) | Training partition (added) |
| A-M | [`openai/whisper-medium`](https://huggingface.co/openai/whisper-medium) | None (added) |
| C-M | `openai/whisper-medium` + LoRA | Training partition (added) |
| C-MQ | `openai/whisper-medium` + QLoRA (4-bit base) | Training partition (added) |
| B2 | Best of three published Egyptian Arabic Whisper Small fine-tunes, chosen on validation | None (addendum; replaces B) |
| A-T | [`openai/whisper-large-v3-turbo`](https://huggingface.co/openai/whisper-large-v3-turbo) | None (addendum) |
| C-T, C-TQ | Whisper Large-v3 Turbo + LoRA, + QLoRA | Training partition (addendum) |
| C2, C-M2, C-MQ2 | Small and Medium, best run of both training rounds | Training partition (addendum, round 2) |

Systems marked "added" go beyond the proposal. They compare LoRA with QLoRA (the frozen base loaded in 4-bit NF4, Dettmers et al., 2023) and Small with Medium, under the same protocol and selection rules. A QLoRA system is decoded on the same 4-bit base it was trained on. Large-v3 itself is left out to stay within an 8 GB laptop GPU; Large-v3 Turbo (4 decoder layers) fits.

**System B is not a fine-tune.** Found after the final evaluation: the published weights of `MAdel121/whisper-small-egyptian-arabic` are byte-identical to `openai/whisper-small`, so B scores exactly like A. B stays in the frozen results and is reported as such; B2 replaces it in the addendum.

**Addendum.** Systems added after the freeze are declared in `configs/protocol_addendum.json`, never in the frozen `configs/protocol.json`. They use the frozen decoding, are chosen on validation only, are fixed in `configs/frozen_addendum.json` before any of their test predictions, and are scored once in `results/tables/addendum_evaluation.json`. Round 2 was designed after the round-1 test results were known, so the frozen round stays the pre-planned result and round 2 is reported as a follow-up.

The training partition is the project's natural speech plus the MGB-3 training programmes. Read speech (IDs `R##`) is training-only and used only by configurations that list it in `extra_sources`. The declared comparisons and success pairs are in `configs/protocol.json`.

Every system receives identical audio and identical decoding settings:

| Setting | Value |
|---|---|
| Language / task | Arabic / transcribe |
| Decoding | Beam size 5, no sampling (temperature 0 where supported) |
| Timestamps | Off |
| Prompt | None |
| Previous-text conditioning | Off |
| Audio | 16 kHz, mono |

The settings are defined in [`configs/protocol.json`](configs/protocol.json).

## Evaluation protocol

- One versioned scoring function is applied identically to the references and to every system. It is frozen before any test run.
- The primary score is pooled strict WER. CER is reported as well. A relaxed WER (word-final Ta Marbuta/Ha folding and an optional spelling table that contained only the header at freeze) is a sensitivity check only.
- The test programmes are used only for the final evaluation. The evaluation selects adapters on validation. The team chose the C-T app default after seeing the follow-up test results. Before the initial freeze, `echo.corpus` refuses to read the test partition until `configs/frozen.json` exists.
- LoRA and QLoRA settings (rank, adapted layers, learning rate, training length) are chosen on validation only, then frozen. Every run is logged, including failures.
- Uncertainty is reported as paired WER differences with 95% percentile intervals from 2,000 bootstrap resamples of whole test programmes.

**Success target.** At least a 10% relative reduction in pooled strict WER for C versus A, improvement on at least 5/6 of the test programmes (10 of 12; the proposal's 5 of 6 speakers, same share), and a positive reduction under relaxed scoring. C met all three criteria, reducing strict WER from 74.73% to 43.18% and improving on 11 of 12 programmes.

## Data

| Partition | Content | Units | Hours |
|---|---|---|---|
| Train | MGB-3 training programmes | 23 programmes | 3.76 |
| Train | Project natural speech (S02) | 1 speaker | 0.17 |
| Train, opt-in | Project read speech (R01, R02) | 2 readers | 0.25 |
| Validation | MGB-3 programmes | 10 programmes | 1.63 |
| Test | MGB-3 programmes, locked until the freeze | 12 programmes | 1.99 |

- **MGB-3** ([Hugging Face mirror](https://huggingface.co/datasets/MightyStudent/Egyptian-ASR-MGB-3), revision `278ac692`) is Egyptian broadcast speech from about 80 YouTube programmes in seven genres, transcribed by hand. It has no speaker labels, so whole programmes are the unit (IDs `M` + programme number, for example `M25` = cooking 25). `scripts/01b_make_public_split.py` splits each genre into contiguous blocks of programmes (seed 42), so every genre is in every partition and consecutive episodes of a show stay together. The split is fixed in [`configs/split_public.json`](configs/split_public.json). `scripts/03f_import_public.py` converts its transcripts to the project spelling guide and excludes 87 of 1,159 segments: 21 longer than Whisper's 30 s window and 66 whose transcript does not match the audio by speaking rate. Neither the mirror nor the MGB site (which refuses automated access) states a licence we could read; it is used for non-commercial academic research with citation.
- **Project recordings** are consented, private, and live outside the repository. The natural-speech speaker split in [`configs/split.json`](configs/split.json) (seed 42) is unchanged; speakers recorded later can still be added and evaluated as a separate diary test.
- **Emotion model.** Cross-lingual (decision of 2026-12-05): trained and tuned on English acted speech (RAVDESS, CREMA-D), tested on the Egyptian speakers who recorded the acted set (56 clips, one take per available style, with sad speech from only one speaker). MFCC and prosody SVM (the proposal's) against an SVM on frozen Whisper Small encoder features.

Data is private and for academic use only. It lives outside the repository at `C:\ECHO_DATA`, which can be relocated with the `ECHO_DATA` environment variable.

```
C:\ECHO_DATA
├── consent/     consent records
├── raw/         original recordings
├── wav16k/      converted 16 kHz mono audio
├── clips/       clips (S##, R##, and one folder per MGB-3 programme M##)
├── public/      downloaded public datasets and their import reports
├── emotion/     acted-emotion recordings
├── manifests/   clip manifests and transcripts
├── predictions/ model outputs, written once
├── checkpoints/ LoRA and QLoRA adapters
└── diary/       entries saved by the app
```

Audio, consent records, checkpoints and predictions are never committed, and `.gitignore` blocks the common file types. File naming, manifest columns and consent handling are described in [`docs/data_protocol.md`](docs/data_protocol.md), and the spelling conventions in [`docs/transcription_guide.md`](docs/transcription_guide.md).

## How to run

Follow [the run order](docs/run_order.md). Keep the saved freezes and reports in place to review the archived experiments. Without them, notebooks 03, 04 and 07 can start training or inference. Pilot inference, new vocal-style experiments and study-plan creation require explicit opt-in. The times below describe fresh runs.

| Notebook | What it does | Time on an RTX 3070 8 GB |
|---|---|---|
| `00_corpus_overview` | Clips, hours and checks per partition and source | seconds |
| `01_scoring_tools` | The scorer on worked examples | seconds |
| `02_pilot` | A and B on the project's own training speech: runs, speed, first errors | minutes |
| `03_lora_training` | Validation baselines A, B, A-M; all 10 LoRA and QLoRA runs; selection; freeze | many hours |
| `04_final_evaluation` | Test predictions for every system, once; tables, bootstrap, success criteria, figures | about an hour |
| `07_addendum_b2_turbo` | B2 candidates, Turbo baseline, 7 round-2 runs, selection, addendum freeze, one test run; figures for every system | many hours |
| `05_vocal_style_classifier` | Vocal-style classifier: English data import, Egyptian recordings, selection, freeze, test once | about an hour the first time |
| `06_usability_study` | Review the paired study or prepare a new study | minutes |

Before the freeze step in notebook 03, commit the code (`src`, `scripts`, `configs`, `app`, `tests`): the freeze records the commit and refuses a modified code state. Notebook outputs, logs and results may change.

## Pipeline

| Step | Command |
|---|---|
| Cut a recording into clips with a blank transcription sheet | `python scripts/03_convert_audio.py <recording> <prefix>` |
| Cut a read-script recording, one clip per line, text pre-filled | `python scripts/03d_cut_read_script.py <recording> SC## <prefix>` (see [docs/reading_scripts](docs/reading_scripts/README.md)) |
| Register the transcribed clips | `python scripts/03b_register_clips.py <clip folder> <S##, P## or R##> --annotator <initials>` |
| English acted-emotion data, once | `python scripts/03g_import_english_emotion.py` |
| Cut and register Egyptian acted recordings | `python scripts/03h_cut_emotion.py C:/ECHO_DATA/raw/emotion/<speaker>` |
| Check the corpus | `python scripts/04_check_corpus.py` |
| Baselines on validation | `python scripts/05_transcribe.py --system A --partition val`, then `B`, `A-M` |
| Score a prediction file | `python scripts/06_score.py C:/ECHO_DATA/predictions/A_val.json` |
| Train each LoRA configuration | `python scripts/07_train_lora.py s_r16_attn` (one per file in `configs/lora/`) |
| Transcribe validation with the best adapter | `python scripts/05_transcribe.py --system C --partition val --adapter C:/ECHO_DATA/checkpoints/<run>/best` |
| Commit, then freeze | `python scripts/08_freeze_protocol.py --select C=<run> [--select C-Q=<run> --select C-M=<run> --select C-MQ=<run>]` |
| Test predictions, once per system | `python scripts/05_transcribe.py --system A --partition test` (A, B, C, and A-M, C-M if used) |
| Final evaluation | `python scripts/09_final_evaluation.py` |
| Addendum: commit, then freeze | `python scripts/08b_freeze_addendum.py --b2 <candidate> --select C-T=<run> ...` |
| Addendum evaluation, once | `python scripts/09b_addendum_evaluation.py` |
| Vocal-style classifier | `python scripts/10_train_emotion.py`, commit, `--freeze`, commit, then `--test` once |
| Diary app | `python app/app.py --system C --adapter <frozen adapter_dir>` |

The notebooks run these steps for you; the commands are listed for running a single step by hand.

## Repository layout

```
ECHO/
├── app/                       Local diary app (Flask) with study mode
├── configs/
│   ├── protocol.json          Fixed decoding settings and system definitions
│   ├── split.json             Frozen speaker-to-partition assignment
│   ├── *_header.csv           Column headers for the manifests and transcripts
│   ├── emotion_sentences.csv  The 8 fixed emotion-corpus sentences
│   ├── scoring/               Hesitation list and alternative spellings
│   ├── lora/                  The declared LoRA search space, one JSON file per run
│   └── frozen.json            Written once by 08_freeze_protocol.py; unlocks the test partition
├── docs/                      Data protocol, transcription guide, decision log
├── logs/                      Environment records, GPU profile, run logs
├── notebooks/                 One notebook per phase
├── results/                   Tables and figures (no transcripts)
├── scripts/                   Numbered, runnable scripts
├── src/echo/
│   ├── paths.py               Data and repository locations
│   ├── records.py             Write-once outputs, run log, seeds
│   ├── audio.py               Audio conversion and loading
│   ├── corpus.py              Clips and references by partition, test-partition guard
│   ├── scoring/               The single scoring function
│   ├── asr.py                 Systems A, B and C under the fixed protocol
│   ├── lora.py                LoRA training with validation early stopping
│   ├── evaluation.py          Result tables, paired speaker bootstrap, success criteria
│   ├── emotion.py             Vocal-style features (MFCC, Whisper encoder) and SVM
│   ├── sentiment.py           Optional text sentiment
│   └── diary.py               Local diary storage
├── tests/                     Unit tests through each module's interface
├── pyproject.toml             Package and pytest settings
├── requirements.txt           Pinned package versions
├── LICENSE
└── README.md
```

Each module's docstring states its interface. Callers and tests use only that interface; for example, the number normalizer and alignment code inside `scoring/` are reached through `normalize()` and `score()`. `corpus.py` is the single place that refuses the test partition until the protocol is frozen.

## Getting started

Developed on Windows 11 with Python 3.13 and an NVIDIA RTX 3070 Laptop GPU (8 GB, CUDA 12.4). From the repository root in PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cu124
pip install -r requirements.txt
pip install -e .
```

The full sequence from recording to final numbers is in [`docs/run_order.md`](docs/run_order.md).

`pip install -e .` makes `src/echo` importable from scripts, notebooks and tests. Run the tests with `python -m pytest`.

| Script | Purpose | Status |
|---|---|---|
| `scripts/00_env_info.py` | Records Python, CUDA, GPU and package versions to `logs/env_info.json` | Ready |
| `scripts/01_make_split.py` | Creates `configs/split.json` with seed 42. Stops if the file already exists | Ready, already run |
| `scripts/01b_make_public_split.py` | Creates `configs/split_public.json`, the MGB-3 programme split. Stops if the file already exists | Ready, already run |
| `scripts/02_gpu_profile.py` | Measures peak GPU memory and step time for Whisper Small with LoRA. Writes `logs/gpu_profile.json` | Ready, already run |
| `scripts/03_convert_audio.py` | Converts a recording to 16 kHz mono WAV and cuts 5 to 20 second clips at pauses | Ready |
| `scripts/03d_cut_read_script.py` | Cuts a reading of a script into one clip per line and pre-fills the transcription sheet | Ready |
| `scripts/03e_make_reading_sheets.py` | Makes printable reading sheets with instructions from the 20 scripts | Ready |
| `scripts/03f_import_public.py` | Imports MGB-3 by programme into train, validation and test, converted to the spelling guide, with quality exclusions | Ready, already run |
| `scripts/03b_register_clips.py` | Adds transcribed clips to the diary manifest and transcripts | Ready |
| `scripts/03c_register_emotion.py` | Converts and registers acted-emotion clips recorded one per file | Ready |
| `scripts/03g_import_english_emotion.py` | Imports RAVDESS and CREMA-D and splits their speakers | Ready |
| `scripts/03h_cut_emotion.py` | Cuts each Egyptian acted recording into its eight sentences and registers them | Ready |
| `scripts/04_check_corpus.py` | Checks the manifests against the speaker split | Ready |
| `scripts/05_transcribe.py` | Transcribes a partition with one system; never overwrites | Ready |
| `scripts/06_score.py` | Scores predictions: strict WER, relaxed WER and CER | Ready |
| `scripts/07_train_lora.py` | Trains one LoRA configuration with validation early stopping | Ready |
| `scripts/08_freeze_protocol.py` | Freezes the scorer, protocol and selected checkpoint before testing | Ready |
| `scripts/09_final_evaluation.py` | Final held-out evaluation with the paired bootstrap | Ready |
| `scripts/10_train_emotion.py` | Selects, freezes and evaluates the vocal-style classifier | Ready |

## Notebooks

One notebook per phase in `notebooks/`, from `00_corpus_overview` to `07_addendum_b2_turbo`. Each calls the code in `src/echo` and reads the outputs of the scripts above. Run them from the `notebooks/` folder or the repository root. Notebook outputs can contain private transcripts, so clear all outputs before committing.

## Compute

At batch size 1 with gradient checkpointing and bf16 autocast, Whisper Small with LoRA peaked at roughly 2.1 to 2.7 GB of GPU memory across ranks 8 to 32 and both adapter scopes tried (attention-only and all linear layers). It fits the 8 GB card with room to spare, so no smaller-model fallback is planned. These figures use synthetic inputs at the full padded length and measure memory and speed only. Details are in `logs/gpu_profile.json`.

## Roadmap

- [x] Environment and package versions recorded
- [x] Speaker split fixed (14 / 4 / 6)
- [x] GPU memory profiling
- [x] Scoring and data tools: normalization, WER and CER, manifest checks, audio conversion, inference runner
- [x] LoRA training with validation-based selection and early stopping (code)
- [x] Final evaluation with a paired bootstrap over whole test programmes (code)
- [x] Vocal-style classifier: SVM on MFCC and prosody features (code)
- [x] Local diary app with editing, playback, save, delete and study mode
- [x] Pilot: first recording transcribed; B runs; spelling and hesitation rules drafted on development data
- [x] Public data: MGB-3 imported, cleaned and split by programme into train, validation and test
- [x] Notebooks run the full pipeline (baselines, training, selection, freeze, final test)
- [x] Train, select and freeze (notebook 03)
- [x] Final evaluation (notebook 04)
- [x] Addendum: B2, Whisper Large-v3 Turbo and round 2 (notebook 07)
- [x] Exploratory vocal-style evaluation on two Egyptian speakers
- [x] Formative study with two testers and 20 corrections
- [x] [Report, research paper, presentation and rehearsal guide](deliverables/)

## Limitations

- The test set is Egyptian broadcast speech (12 MGB-3 programmes), not diary speech, so it shows how well the systems transcribe unseen Egyptian Arabic programmes, not how well the diary app works for its users.
- MGB-3 has no speaker labels. Programmes are split whole and consecutive episodes are kept together, but a presenter who appears in two non-adjacent programmes could be in training and test.
- Twelve test programmes give wide intervals and no population-level conclusions. The 5/6 improvement pattern is a consistency target, not a significance claim.
- Most training audio is broadcast speech; the project's own recordings are a small share of it.
- Adaptation can teach a model the project's spelling conventions as well as improve acoustic recognition. The relaxed-WER check exists to expose gains that depend on convention.
- The vocal-style classifier is trained on acted English expression, tested on two Egyptian speakers, and is not validated on natural diary speech.
- The optional text sentiment output is an unevaluated demonstration feature.

## Team

| Member | Responsibility |
|---|---|
| Ammar Ahmed | ASR baselines, LoRA adaptation and integration |
| Youssef Mahmoud | Recruitment, consent, first-pass transcription and preprocessing |
| Mariam Zakary | Independent annotation review and vocal-emotion modelling |
| Mostafa Magdy | Annotation adjudication, evaluation and application demo |

## References

1. Radford et al. (2023). [Robust Speech Recognition via Large-Scale Weak Supervision](https://arxiv.org/abs/2212.04356). ICML.
2. Hu et al. (2022). [LoRA: Low-Rank Adaptation of Large Language Models](https://arxiv.org/abs/2106.09685). ICLR.
3. Habash, Diab and Rambow (2012). [Conventional Orthography for Dialectal Arabic](https://aclanthology.org/L12-1328/). LREC.

## License

The code is released under the [MIT License](LICENSE). The license does not cover the corpus, which is private and not distributed.
