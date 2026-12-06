# Diary app

A local Flask app for recording and correcting diary entries. Nothing leaves the computer: models load from the local cache only, and entries are stored in `ECHO_DATA/diary` through `src/echo/diary.py`.

## Run

```powershell
python app/app.py --system A
python app/app.py --system C --adapter C:/ECHO_DATA/checkpoints/<run>/best
```

Then open http://127.0.0.1:5000. Add `--sentiment` to show text sentiment, if `CAMeL-Lab/bert-base-arabic-camelbert-da-sentiment` is already in the local Hugging Face cache. The vocal style appears once `scripts/10_train_emotion.py` has saved `ECHO_DATA/checkpoints/emotion_svm.joblib` (the vocal-style system with the better English validation score; the Whisper-feature model runs on the CPU).

## Features

- Record a 5 to 20 second entry in the browser; recording stops at 20 seconds.
- Edit the transcript. The original ASR text is kept beside every edit.
- Replay, save and delete entries. Delete removes the audio and the text permanently, after a confirmation.
- The expressed vocal style is labelled as a description of the voice, not of the user's feelings.
- Optional text sentiment is shown separately, labelled as an unevaluated demonstration. The two outputs are never merged into a mood score.
- Diary actions (saved, edited, replayed, deleted) are logged without any text to `ECHO_DATA/study/app_events.jsonl` for the task-completion part of the usability study.

## Usability study mode

Notebook 06 writes `ECHO_DATA/study/plan.json`, which assigns each participant matched validation clips drafted by A and by C, counterbalanced, with the system hidden. Each participant opens http://127.0.0.1:5000/study?p=U1 (U2, U3, U4), corrects each draft and presses Done. Correction seconds, replays and the final text go to `ECHO_DATA/study/log.jsonl`.
