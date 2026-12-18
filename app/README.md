# Diary app

A local Flask app for recording and correcting diary entries. Nothing leaves the computer: models load from the local cache only, and entries are stored in `ECHO_DATA/diary` through `src/echo/diary.py`.

## Run

```powershell
python app/app.py
python app/app.py --system A
python app/app.py --system C --adapter C:/ECHO_DATA/checkpoints/<run>/best
```

With no `--system`, the app runs C-T, Whisper Large-v3 Turbo with its frozen LoRA adapter. This demo default was chosen on 2026-12-07 knowing the test results, so it is not a validation-based selection (on validation C-TQ was lowest, 32.46% against 32.50%); see `docs/decisions.md`. A system named without `--adapter` gets its frozen adapter. The menu, Settings and About name the model in use. Then open http://127.0.0.1:5000. Add `--sentiment` to show text sentiment, if `CAMeL-Lab/bert-base-arabic-camelbert-da-sentiment` is already in the local Hugging Face cache. The vocal style appears once `scripts/10_train_emotion.py` has saved `ECHO_DATA/checkpoints/emotion_svm.joblib` (the vocal-style system with the better English validation score).

## Pages

- `/` **Record.** Each person first picks their diary or makes one: a name and an optional PIN of 4 to 8 digits (stored as a salted PBKDF2 hash). Then: a record button (or the Space key), a live level meter, a 20 second limit, the transcript to check and fix, and Save (Ctrl + Enter). Recent entries and simple counts sit below.
- `/journal` every entry of the signed-in person, grouped by day: search, filter by vocal style, replay, edit (the original ASR text stays beside every edit and can be shown), delete after a confirmation, and download as a text file.
- `/settings` profile, language, download, the recognizer in use, switch person, and deleting the whole diary (type the name to confirm).
- `/about` the project and its frozen results, with a listening comparison on validation clips.
- `/study` the usability study (below).
- `/collect` and `/talk` collect training speech from new speakers, one person at a time, without a diary sign-in. On `/collect` a speaker writes a few lines about their day and reads them aloud one sentence per clip (read speech, `R##`). On `/talk` a speaker talks freely for up to 3 minutes per recording; the app cuts a recording over 20 seconds at its pauses into clips of 5 to 20 seconds, and the person running the session types what was said in each clip into an empty box (free speech, `F##`); clips can wait for their transcript in a queue on the first step. Names and student IDs go only to `ECHO_DATA/consent/`; see section 7 of `docs/run_order.md` for checking and registering the clips.

Every page is in English and Arabic (right to left). Entries of other people are never served; five wrong PINs lock that diary for a minute. The microphone needs a secure page, so record on the computer that runs the app (http://127.0.0.1:5000), not from another machine.

## Outputs

- The expressed vocal style is labelled as a description of the voice, not of the user's feelings.
- Optional text sentiment is shown separately, labelled as a demonstration. The two outputs are never merged into a mood score.
- During consented study tasks, only actions from the matching study diary go to `ECHO_DATA/study/app_events.jsonl` without text. Facilitator ticks determine unaided completion.

## Usability study mode

For a new study only, notebook 06 with `CREATE_NEW_PLAN = True` writes `ECHO_DATA/study/plan.json`, which assigns each participant matched validation clips drafted by A and by C, counterbalanced, with the system hidden. The whole session runs on the `/study` page: the tester agrees to the consent text (the name goes only to `ECHO_DATA/consent/study_key.csv`), corrects each draft and presses Done (correction seconds, replays and the final text go to `ECHO_DATA/study/log.jsonl`), then does the diary tasks, which the person running the session ticks with notes (`ECHO_DATA/study/tasks.json`). The page shows each tester's progress and, after U1 and U2 (the study ends after this pair), a first summary.
