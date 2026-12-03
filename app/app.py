"""ECHO local diary app (Flask). Everything runs on this machine.

Diary mode (http://127.0.0.1:5000/): record a 5 to 20 second entry, see the
transcript, the expressed vocal style and optional text sentiment, edit,
replay, save and delete. The original ASR text is kept beside every edit.

Study mode (http://127.0.0.1:5000/study?p=U1): a participant corrects the
clips assigned in ECHO_DATA/study/plan.json (made in notebook 06). The system
behind each draft is hidden. Each item logs correction seconds, replays and
the final text to ECHO_DATA/study/log.jsonl. Diary actions (saved, edited,
replayed, deleted) go to ECHO_DATA/study/app_events.jsonl without any text.

Usage:
    python app/app.py --system A
    python app/app.py --system C --adapter C:/ECHO_DATA/checkpoints/s_r16_attn/best
    python app/app.py --system A --sentiment     (only if the model is cached)
"""

import argparse
import json
import os
import sys
import tempfile
import time
import uuid
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")  # never download at run time
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from flask import Flask, abort, jsonify, request, send_file  # noqa: E402

from echo import corpus, diary, paths, sentiment  # noqa: E402
from echo.asr import Recognizer  # noqa: E402
from echo.audio import convert, load  # noqa: E402

STATIC = Path(__file__).resolve().parent / "static"
STUDY_DIR = paths.DATA_ROOT / "study"
EMOTION_MODEL = paths.CHECKPOINTS_DIR / "emotion_svm.joblib"
MIN_S, MAX_S = 5.0, 20.0

app = Flask(__name__, static_folder=str(STATIC), static_url_path="/static")
state = {"recognizer": None, "system": None, "emotion": None, "sentiment": False, "pending": {}}


def _app_event(entry_id, event):
    """Task-completion log for the usability study: actions only, no text."""
    STUDY_DIR.mkdir(parents=True, exist_ok=True)
    with open(STUDY_DIR / "app_events.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"time": time.time(), "entry": entry_id, "event": event}) + "\n")


# Diary mode

@app.get("/")
def index():
    return send_file(STATIC / "index.html")


@app.get("/api/status")
def status():
    return jsonify({"system": state["system"], "style": state["emotion"] is not None,
                    "sentiment": state["sentiment"]})


@app.post("/api/transcribe")
def transcribe():
    upload = request.files.get("audio")
    if upload is None:
        abort(400, "no audio")
    with tempfile.TemporaryDirectory() as tmp:
        raw, wav = Path(tmp) / "input", Path(tmp) / "entry.wav"
        upload.save(raw)
        convert(raw, wav)
        audio = load(wav)
    duration = len(audio) / 16000
    text = state["recognizer"].transcribe(audio)
    style = None
    if state["emotion"] is not None:
        from echo.emotion import predict
        style = str(predict(state["emotion"], audio))
    senti = sentiment.sentiment(text) if state["sentiment"] and text else None
    token = uuid.uuid4().hex
    state["pending"] = {token: (audio, text, style, senti)}  # one unsaved entry at a time
    return jsonify({"token": token, "asr_text": text, "style": style, "sentiment": senti,
                    "duration": round(duration, 1),
                    "warning": None if MIN_S <= duration <= MAX_S
                    else f"Entries should be 5 to 20 seconds; this one is {duration:.1f} s."})


@app.post("/api/entries")
def create_entry():
    body = request.get_json()
    pending = state["pending"].pop(body.get("token"), None)
    if pending is None:
        abort(404, "nothing to save")
    audio, text, style, senti = pending
    entry_id = diary.save(audio, text, state["system"], style=style, sentiment=senti)
    if body.get("transcript") is not None and body["transcript"] != text:
        diary.update(entry_id, body["transcript"])
    diary.log_event(entry_id, "saved")
    _app_event(entry_id, "saved")
    return jsonify(diary.get(entry_id))


@app.get("/api/entries")
def list_entries():
    return jsonify(diary.entries())


@app.put("/api/entries/<entry_id>")
def edit_entry(entry_id):
    diary.update(entry_id, request.get_json()["transcript"])
    _app_event(entry_id, "edited")
    return jsonify(diary.get(entry_id))


@app.post("/api/entries/<entry_id>/event")
def entry_event(entry_id):
    event = request.get_json().get("event")
    if event not in ("replayed",):
        abort(400)
    diary.log_event(entry_id, event)
    _app_event(entry_id, event)
    return jsonify(ok=True)


@app.delete("/api/entries/<entry_id>")
def delete_entry(entry_id):
    diary.delete(entry_id)
    _app_event(entry_id, "deleted")
    return jsonify(ok=True)


@app.get("/api/entries/<entry_id>/audio")
def entry_audio(entry_id):
    return send_file(diary.audio_path(entry_id), mimetype="audio/wav")


# Study mode

def _plan():
    plan = json.loads((STUDY_DIR / "plan.json").read_text(encoding="utf-8"))
    clips = {c["clip_id"]: c for c in corpus.diary_clips(plan["partition"])}
    preds = {}
    for s in {i["system"] for items in plan["participants"].values() for i in items}:
        f = paths.PREDICTIONS_DIR / f"{s}_{plan['partition']}.json"
        preds[s] = json.loads(f.read_text(encoding="utf-8"))["predictions"]
    return plan, clips, preds


def _item(participant, index):
    plan, clips, preds = _plan()
    items = plan["participants"].get(participant)
    if items is None or not 0 <= index < len(items):
        abort(404)
    item = items[index]
    return item, clips[item["clip_id"]], preds[item["system"]][item["clip_id"]], len(items)


@app.get("/study")
def study_page():
    return send_file(STATIC / "study.html")


@app.get("/api/study/<participant>/<int:index>")
def study_item(participant, index):
    item, clip, text, total = _item(participant, index)
    return jsonify({"index": index, "total": total, "text": text,
                    "audio": f"/api/study/{participant}/{index}/audio"})  # system stays hidden


@app.get("/api/study/<participant>/<int:index>/audio")
def study_audio(participant, index):
    _, clip, _, _ = _item(participant, index)
    return send_file(clip["wav_path"], mimetype="audio/wav")


@app.post("/api/study/<participant>/<int:index>")
def study_submit(participant, index):
    item, clip, text, _ = _item(participant, index)
    body = request.get_json()
    record = {"time": time.time(), "participant": participant, "index": index,
              "clip_id": item["clip_id"], "system": item["system"],
              "audio_seconds": clip["duration"], "edit_seconds": float(body["seconds"]),
              "replays": int(body.get("replays", 0)), "asr_text": text,
              "final_text": body["final_text"]}
    STUDY_DIR.mkdir(parents=True, exist_ok=True)
    with open(STUDY_DIR / "log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return jsonify(ok=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", default="A")
    ap.add_argument("--adapter")
    ap.add_argument("--sentiment", action="store_true")
    ap.add_argument("--port", type=int, default=5000)
    args = ap.parse_args()
    print(f"Loading system {args.system} ...")
    state["recognizer"], state["system"] = Recognizer(args.system, args.adapter), args.system
    if EMOTION_MODEL.exists():
        import joblib
        state["emotion"] = joblib.load(EMOTION_MODEL)
    if args.sentiment:
        if not sentiment.available():
            sys.exit(f"STOP: {sentiment.MODEL} is not in the local cache.")
        state["sentiment"] = True
    app.run(host="127.0.0.1", port=args.port, debug=False)


if __name__ == "__main__":
    main()
