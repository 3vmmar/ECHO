# Data protocol

How ECHO data is named, stored and tracked. The DSAI 456 project proposal is the source of truth; this page records how the team applies it.

## Storage

All data lives in `C:\ECHO_DATA` (or the folder named by the `ECHO_DATA` environment variable), never in the repository.

| Folder | Contents |
|---|---|
| `consent/` | Consent records and the private keys linking people to speaker IDs and usability-study codes |
| `raw/` | Original recordings, never modified |
| `wav16k/` | 16 kHz mono conversions of the originals |
| `clips/` | Diary clips of 5 to 20 seconds |
| `emotion/` | Acted-emotion clips (Egyptian) and the vocal-style feature caches |
| `public/` | Public data: MGB-3, RAVDESS and CREMA-D (and their 16 kHz copies) |
| `manifests/` | `diary_manifest.csv`, `transcripts.csv`, `emotion_manifest.csv` |
| `predictions/` | Model outputs, written once and never overwritten |
| `checkpoints/` | LoRA adapters |
| `diary/` | Entries saved by the local app |

## Speaker IDs

- Speakers get pseudonymous IDs `S01` to `S24` in recruitment order. The partition for each ID is fixed in `configs/split.json` (14 train, 4 validation, 6 test).
- The key linking people to IDs stays in `consent/`.
- Pilot speakers get IDs `P01`, `P02`, ... with the partition `pilot`. They are never given a corpus ID.
- Read-speech speakers, who read a prepared script instead of speaking freely, get IDs `R01`, `R02`, ... with the partition `train`. They are not part of the 24-speaker natural-speech corpus, never appear in validation or test, and are used only by LoRA configurations whose `extra_sources` lists `"read"`. A reader must not be one of the 24 corpus speakers; the consent key in `consent/` records who each reader is.
- Read speech is collected with the 20 scripts in `docs/reading_scripts/` (instructions there). Each reader of each script gets their own `R##` ID.
- Free-speech speakers, who talk freely on the app's `/talk` page (up to 3 minutes per recording, cut at pauses into clips of 5 to 20 seconds) while a team member types each clip's transcript from the audio, get IDs `F01`, `F02`, ... with the partition `train`, under the same rules as read speech: never in validation or test, used only by LoRA configurations whose `extra_sources` lists `"free"`, and never one of the 24 corpus speakers. Names and student IDs are kept only in `consent/talk_key.csv`.
- MGB-3 programmes get IDs `M` + programme number (for example `M25` = cooking_25), because MGB-3 has no speaker labels. Whole programmes are assigned to train, validation or test by `configs/split_public.json` (`scripts/01b_make_public_split.py`, seed 42). Clips may be 1 to 30 seconds. Transcripts are converted to `docs/transcription_guide.md` by `scripts/03f_import_public.py`, which also excludes segments whose transcript does not match the audio. Public data is a default source in every partition (decision of 2026-12-03).
- Text-to-speech audio gets IDs `T01`, `T02`, ... (one per synthetic voice) with the partition `train`, and is used only by configurations whose `extra_sources` lists `"tts"`. A voice must not be cloned from, or chosen to imitate, any corpus speaker. Record the TTS service, voice, model and the service's terms on using its output for model training in the consent key. The reference is the script text given to the TTS, checked against the audio.

## File names (proposed)

- Diary clips: `<speaker>_<4-digit index>.wav`, for example `S07_0012.wav`.
- Emotion clips: `<speaker>_E<sentence>_<style>_<take>.wav`, for example `S07_E3_sad_2.wav`.

## Manifests

Column headers live in `configs/`. Fill one row per clip.

**Diary manifest** (`configs/manifest_header.csv`)

| Column | Meaning |
|---|---|
| `speaker_id` | `S01` to `S24` |
| `partition` | `train`, `val` or `test`; must match `configs/split.json` |
| `clip_id` | Unique clip name, for example `S07_0012` |
| `source_recording` | Raw file that `start` and `end` refer to |
| `start`, `end` | Clip boundaries in seconds within the source recording |
| `duration` | Clip length in seconds (5 to 20) |
| `environment` | Recording conditions |
| `wav_path` | Clip path relative to `ECHO_DATA` |
| `transcript_version` | Transcript version used as the reference |
| `mixed_language` | `1` if the clip contains English words, else `0` |
| `second_annotated` | `1` if the clip is in the independent second-annotation sample, else `0` |
| `status` | `ok` or `excluded` |
| `exclusion_reason` | For excluded clips: `unintelligible`, `overlap` or another short reason |

**Transcripts** (`configs/transcripts_header.csv`)

| Column | Meaning |
|---|---|
| `clip_id` | Matches the diary manifest |
| `transcript_version` | Version label |
| `pass` | `first`, `second` or `adjudicated` |
| `annotator` | Annotator initials |
| `text` | The transcript, written according to `docs/transcription_guide.md` |

**Emotion manifest** (`configs/emotion_manifest_header.csv`)

| Column | Meaning |
|---|---|
| `speaker_id`, `partition` | As in the diary manifest |
| `clip_id` | Unique clip name |
| `sentence_id` | 1 to 8, matching `configs/emotion_sentences.csv` |

Every Egyptian vocal-style speaker is an evaluation speaker, so `partition` is always `test` here (decision of 2026-12-05). Recordings of all eight sentences in one file are cut by `03h_cut_emotion.py`.

**English emotion manifest** (`english_emotion_manifest.csv`, written by `03g_import_english_emotion.py`)

| Column | Meaning |
|---|---|
| `dataset` | `ravdess` or `cremad` |
| `speaker_id`, `gender` | `ravdess_01` to `ravdess_24`, `cremad_1001` to `cremad_1091`; the dataset's gender label |
| `partition` | `train`, `val` or `test` from `configs/split_english_emotion.json` |
| `clip_id`, `intended_style`, `intensity`, `sentence` | From the original file name |
| `duration`, `wav_path`, `status`, `exclusion_reason` | As in the diary manifest |
| `intended_style` | `happy`, `sad`, `angry` or `neutral` |
| `take` | `1` or `2` |
| `duration`, `wav_path`, `status`, `exclusion_reason` | As in the diary manifest |

## Consent and withdrawal

- Consent covers collection, transcription, model training, retention through course assessment and deletion within 90 days after final grading. Demo playback is consented to separately.
- A withdrawal, including after data is frozen, removes that person's data and triggers a documented revision or rerun, recorded in `docs/decisions.md`.

## Notebook outputs

Notebook outputs can contain private transcripts. Clear all outputs before committing a notebook.
