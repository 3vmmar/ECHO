"""ECHO local diary app (Flask). Everything runs on this machine.

The diary (http://127.0.0.1:5000/): each person signs in to their own profile
(a name and an optional PIN of 4 to 8 digits), records 5 to 20 second
entries, edits the transcript (the original ASR text is kept beside every
edit), replays, searches, exports and deletes. /journal lists every entry,
/settings holds the profile, export and deletion. Entries of other profiles
are never served.

About (/about): the project and its frozen results, read live from
results/tables, with a listening comparison on validation clips (never test
clips) of A and the adapted system the app runs (C when it runs one without an
adapter).

The recognizer: by default C-T, Whisper Large-v3 Turbo with its frozen LoRA
adapter (APP_SYSTEM below). This is the demo default the team chose on
2026-12-07, knowing the test results; it is not a validation-based selection
and changes no frozen result (docs/decisions.md). On validation, C-TQ was
lowest (32.46% against C-T's 32.50% full validation WER).

Collection (/collect): new read-speech speakers (R##) agree to the consent text,
write about their day and read it aloud one sentence at a time. Each kept
sentence becomes a 5 to 20 s clip in ECHO_DATA/collect/R##/ with the sheet that
scripts/03b_register_clips.py reads; names go only to the consent key in
ECHO_DATA/consent/. Not linked from the diary.

Free speech (/talk): new speakers (F##) agree to the consent text and talk
freely about their day, up to 3 minutes per recording. A recording over 20 s is
cut at its pauses into clips of 5 to 20 s (echo.audio.split_at_pauses, as for the
diary corpus). The person running the session then types what was said in each
clip, from the audio alone; a clip can also
wait for a transcript (finished later from the queue on the first step) or
be excluded with a reason. Clips and sheets go to ECHO_DATA/talk/F##/ in the
format scripts/03b_register_clips.py reads; names and student IDs go only to
ECHO_DATA/consent/talk_key.csv. Not linked from the diary.

Usability study (/study): the whole session for each tester (U1 and U2) runs
on one page. The tester agrees to the consent text (the name goes only to
ECHO_DATA/consent/study_key.csv), corrects the clips assigned in
ECHO_DATA/study/plan.json (made in notebook 06; the system behind each draft is
hidden; each item logs correction seconds, replays and the final text to
ECHO_DATA/study/log.jsonl), then does the diary tasks while the person running
the session ticks what they finished without help and writes notes
(ECHO_DATA/study/tasks.json). During an active task session only, matching diary actions
go to ECHO_DATA/study/app_events.jsonl without any text. The page also shows
each tester's progress and, once there is data, a summary for notebook 06.

Usage:
    python app/app.py                      (C-T, the demo default)
    python app/app.py --system A
    python app/app.py --system C           (its frozen adapter)
    python app/app.py --system C --adapter C:/ECHO_DATA/checkpoints/s_r16_attn/best
    python app/app.py --system A --sentiment     (only if the model is cached)
"""

import argparse
import csv
import json
import os
import random
import re
import secrets
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")  # never download at run time
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from flask import Flask, Response, abort, jsonify, redirect, request, send_file, session  # noqa: E402

from echo import corpus, diary, paths, sentiment  # noqa: E402
from echo import records, study  # noqa: E402
from echo.asr import Recognizer, all_systems  # noqa: E402
from echo.audio import SAMPLE_RATE, convert, load, split_at_pauses  # noqa: E402
from echo.scoring import normalize, score  # noqa: E402

STATIC = Path(__file__).resolve().parent / "static"
TABLES = paths.REPO_ROOT / "results" / "tables"
FIGURES = paths.REPO_ROOT / "results" / "figures"
SAMPLE_CLIPS, SAMPLE_SEED = 8, 42
STUDY_DIR = paths.WRITE_ROOT / "study"
COLLECT_DIR = paths.WRITE_ROOT / "collect"
CONSENT_KEY = paths.WRITE_ROOT / "consent" / "collect_key.csv"
STUDY_KEY = paths.WRITE_ROOT / "consent" / "study_key.csv"
STUDY_CONSENT = "study-v1"
STUDY_TASKS = study.TASKS
# The study ends after the first pair of the plan (decision 2026-12-11). U1 and U2 correct the same clips, each
# drafted once by A and once by C, so the pair is balanced on its own. U3 and U4 stay in plan.json, unused.
STUDY_CODES = study.CODES
CONSENT_VERSION = "collect-v1"
COLLECT_LOCK = threading.Lock()
TALK_DIR = paths.WRITE_ROOT / "talk"
TALK_KEY = paths.WRITE_ROOT / "consent" / "talk_key.csv"
TALK_CONSENT = "talk-v3"  # v2: recordings up to 3 minutes, cut into clips; v3: "How it is used" reworded (2026-12-11)
TALK_MAX_S = 180.0
EMOTION_MODEL = paths.CHECKPOINTS_DIR / "emotion_svm.joblib"
MIN_S, MAX_S = 5.0, 20.0

app = Flask(__name__, static_folder=str(STATIC), static_url_path="/static")
MODEL_NAMES = {"openai/whisper-small": "Whisper Small", "openai/whisper-medium": "Whisper Medium",
               "openai/whisper-large-v3-turbo": "Whisper Large-v3 Turbo"}

state = {"recognizer": None, "system": None, "model": None, "emotion": None, "sentiment": False, "pending": {},
         "attempts": {}, "locked": {}, "load_error": None}
# Set once the recognizer (and the vocal-style model, if any) is loaded. The pages are served from the
# start; a transcription request waits for this instead of the server waiting before it listens.
READY = threading.Event()
AUDIO_TYPES = {".wav", ".mp3", ".ogg", ".oga", ".opus", ".m4a", ".flac", ".webm", ".aac", ".mp4"}


def _app_event(event):
    """Log hints only for a consented task session with the matching study profile."""
    code = session.get("study_code")
    if code not in STUDY_CODES or code not in _study_consented():
        return
    if not any(p["id"] == session.get("profile") and p["name"] == code for p in diary.profiles()):
        return
    STUDY_DIR.mkdir(parents=True, exist_ok=True)
    with open(STUDY_DIR / "app_events.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"time": time.time(), "participant": code, "event": event}) + "\n")


# Pages. The diary is the product; About shows the project and its frozen results.

def _page(name):
    return send_file(STATIC / f"{name}.html")


@app.get("/")
def record_page():
    return _page("record")


@app.get("/journal")
def journal_page():
    return _page("journal")


@app.get("/settings")
def settings_page():
    return _page("settings")


@app.get("/about")
def about_page():
    return _page("about")


@app.get("/diary")
def old_diary_page():
    return redirect("/")


def _table(name):
    f = TABLES / f"{name}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


@app.get("/api/results")
def results():
    """The frozen results, as stored in results/tables (nothing is computed here)."""
    final, addendum, style = _table("final_evaluation"), _table("addendum_evaluation"), _table("emotion_evaluation")
    out = {"asr": None, "success": [], "style": None}
    source = addendum or final
    if source:
        out["asr"] = {"pooled": source["tables"]["pooled"],
                      "models": {s: p.get("model") for s, p in source["predictions"].items()},
                      "quantization": {s: p.get("quantization") for s, p in source["predictions"].items()},
                      "programmes": len(next(iter(source["tables"]["speakers"].values()))),
                      "speakers": source["tables"]["speakers"], "mixed": source["tables"].get("mixed_language")}
        out["success"] = (final or {}).get("success", []) + (addendum or {}).get("success", [])
    if style:
        out["style"] = {part: {n: {"macro_f1": r["svm"]["macro_f1"], "ci": [r["bootstrap"]["ci_low"], r["bootstrap"]["ci_high"]],
                                   "dummy": r["dummy"]["macro_f1"]}
                               for n, r in style[part].items() if isinstance(r, dict) and "svm" in r}
                        for part in ("english_test", "egyptian")}
        out["style"]["clips"] = {"english_test": style["english_test"]["clips"], "egyptian": style["egyptian"]["clips"]}
        out["style"]["target"] = style["target_macro_f1"]
    return jsonify(out)


@app.get("/api/curves")
def curves():
    """Validation WER during training of every frozen adapted system's run (logs/runs), on the
    early-stopping validation clips. Validation only; nothing here touches test data."""
    out = {}
    for system, sel in selected().items():
        f = paths.RUNS_DIR / f"{sel['run']}.json"
        if not f.exists():
            continue
        r = json.loads(f.read_text(encoding="utf-8"))
        # Round-1 logs (C, C-M) predate the epoch field: one step is batch_size x grad_accum clips.
        per_step = r["config"]["batch_size"] * r["config"]["grad_accum"] / sum(r["training_clips_by_source"].values())
        out[system] = {"run": sel["run"], "model": r["config"]["base_model"], "clips": r.get("early_stop_clips"),
                       "best_step": r["best_step"], "full_val_wer": r.get("full_val_wer"),
                       "curve": [{"step": p["step"], "epoch": p.get("epoch", round(p["step"] * per_step, 3)),
                                  "wer": p["val_wer"]} for p in r["curve"]]}
    return jsonify(out)


@app.get("/figures/<name>.png")
def figure(name):
    f = FIGURES / f"{name}.png"
    if not name.replace("_", "").isalnum() or not f.exists():
        abort(404)
    return send_file(f, mimetype="image/png")


def _marks(ref, hyp):
    """Word-level alignment for display: each hypothesis word with ok True or False."""
    r, h = normalize(ref).split(), normalize(hyp).split()
    d = [[0] * (len(h) + 1) for _ in range(len(r) + 1)]
    for i in range(len(r) + 1):
        d[i][0] = i
    for j in range(len(h) + 1):
        d[0][j] = j
    for i in range(1, len(r) + 1):
        for j in range(1, len(h) + 1):
            d[i][j] = min(d[i - 1][j - 1] + (r[i - 1] != h[j - 1]), d[i - 1][j] + 1, d[i][j - 1] + 1)
    i, j, out = len(r), len(h), []
    while j > 0:
        if i > 0 and d[i][j] == d[i - 1][j - 1] + (r[i - 1] != h[j - 1]):
            out.append({"w": h[j - 1], "ok": r[i - 1] == h[j - 1]})
            i, j = i - 1, j - 1
        elif i > 0 and d[i][j] == d[i - 1][j] + 1:
            i -= 1
        else:
            out.append({"w": h[j - 1], "ok": False})
            j -= 1
    return out[::-1]


def selected():
    """The frozen adapted systems, chosen on validation: {system: {adapter_dir, full_val_wer, ...}}."""
    out = {}
    for name in ("frozen", "frozen_addendum"):
        f = paths.REPO_ROOT / "configs" / f"{name}.json"
        if f.exists():
            out.update(json.loads(f.read_text(encoding="utf-8")).get("selected", {}))
    return out


# The app's default system, chosen by the team for the demo on 2026-12-07 after the test
# results were known (docs/decisions.md). Its adapter is the frozen one.
APP_SYSTEM = "C-T"


def model_name(system):
    """A readable name, for example "Whisper Large-v3 Turbo + QLoRA"."""
    spec = all_systems()[system]
    name = MODEL_NAMES.get(spec["model"], spec["model"].split("/")[-1])
    if spec["lora"]:
        name += " + QLoRA" if spec.get("quantization") == "4bit" else " + LoRA"  # "+ QLoRA" stays on one line
    return name


def _drafts(system, clips):
    """Validation transcripts of one system for the About clips: its saved validation predictions,
    or, for the running system, decoded once with the loaded recognizer and written once to
    predictions/<system>_val_about.json."""
    full = paths.PREDICTIONS_DIR / f"{system}_val.json"
    if full.exists():
        return json.loads(full.read_text(encoding="utf-8"))["predictions"]
    if system != state["system"]:
        return {}
    rec, f = state["recognizer"], paths.PREDICTIONS_DIR / f"{system}_val_about.json"
    sha = (rec.info["adapter"] or {}).get("sha256")
    if f.exists():
        saved = json.loads(f.read_text(encoding="utf-8"))
        if ((saved["meta"].get("adapter") or {}).get("sha256") == sha
                and all(c["clip_id"] in saved["predictions"] for c in clips)):
            return saved["predictions"]
    start = time.time()
    preds = {c["clip_id"]: rec.transcribe(load(c["wav_path"])) for c in clips}
    if not f.exists():
        records.write_once(f, {"meta": {**rec.info, "partition": "val", "clips": len(clips),
                                        "purpose": "About page listening comparison", "batch_size": 1,
                                        "seconds": round(time.time() - start, 1), "environment": records.snapshot()},
                               "predictions": preds})
    return preds


def _samples():
    """SAMPLE_CLIPS validation clips of 6 to 15 s, drawn at random with a fixed seed, with the drafts of
    A and of the running system (C when the app runs a system without an adapter)."""
    if "samples" not in state:
        clips = sorted((c for c in corpus.diary_clips("val") if 6 <= c["duration"] <= 15), key=lambda c: c["clip_id"])
        picked = random.Random(SAMPLE_SEED).sample(clips, min(SAMPLE_CLIPS, len(clips)))
        running = state["system"]
        other = running if running and all_systems()[running]["lora"] else "C"
        preds = {"A": _drafts("A", picked), other: _drafts(other, picked)}
        state["samples"] = [
            {"clip_id": c["clip_id"], "duration": round(c["duration"], 1), "reference": c["reference"],
             "wav_path": c["wav_path"], "compare": other, "compare_name": model_name(other),
             "drafts": {s: {"text": preds[s][c["clip_id"]], "marks": _marks(c["reference"], preds[s][c["clip_id"]]),
                            "wer": score([c["reference"]], [preds[s][c["clip_id"]]]).wer}
                        for s in ("A", other) if c["clip_id"] in preds[s]}}
            for c in picked]
    return state["samples"]


@app.get("/api/samples")
def samples():
    return jsonify([{k: v for k, v in c.items() if k != "wav_path"} for c in _samples()])


def _input_files():
    """Audio files in the optional input folder (the container's read-only /data), at any depth.
    A missing, empty or unreadable folder gives an empty list."""
    root = paths.INPUT_DIR
    if root is None:
        return []
    try:
        return sorted((f for f in root.rglob("*") if f.is_file() and f.suffix.lower() in AUDIO_TYPES),
                      key=lambda f: f.relative_to(root).as_posix())
    except OSError:
        return []


@app.get("/api/clips")
def clips():
    """Clips the diary can transcribe without a microphone: the About validation clips bundled with the
    app, and any audio file in the input folder."""
    try:
        bundled = [{"label": f"Validation clip {i + 1} ({c['duration']} s)", "url": f"/api/samples/{i}/audio",
                    "source": "sample"} for i, c in enumerate(_samples())]
    except Exception:  # noqa: BLE001  (no bundled validation clips)
        bundled = []
    files = _input_files()
    given = [{"label": f.relative_to(paths.INPUT_DIR).as_posix(), "url": f"/api/clips/input/{i}", "source": "input"}
             for i, f in enumerate(files)]
    return jsonify({"clips": bundled + given, "input_dir": str(paths.INPUT_DIR) if paths.INPUT_DIR else None,
                    "input_files": len(files)})


@app.get("/api/clips/input/<int:i>")
def input_clip(i):
    files = _input_files()
    if not 0 <= i < len(files):
        abort(404)
    return send_file(files[i])


@app.get("/healthz")
def healthz():
    return jsonify({"serving": True, "model_ready": READY.is_set(), "load_error": state["load_error"]})


@app.get("/api/samples/<int:i>/audio")
def sample_audio(i):
    items = _samples()
    if not 0 <= i < len(items):
        abort(404)
    return send_file(items[i]["wav_path"], mimetype="audio/wav")


# Profiles and sessions. A signed cookie holds the signed-in profile; each person sees only
# their own entries.

def _secret_key():
    f = paths.DIARY_DIR / ".secret"
    paths.DIARY_DIR.mkdir(parents=True, exist_ok=True)
    if not f.exists():
        f.write_text(secrets.token_hex(32), encoding="utf-8")
    return f.read_text(encoding="utf-8").strip()


def _me():
    pid = session.get("profile")
    if pid and any(p["id"] == pid for p in diary.profiles()):
        return pid
    return None


def _require_me():
    pid = _me()
    if pid is None:
        abort(401, "sign in first")
    return pid


def _own(entry_id):
    pid = _require_me()
    try:
        entry = diary.get(entry_id)
    except (ValueError, FileNotFoundError):
        abort(404)
    if entry.get("profile") != pid:
        abort(404)
    return entry


@app.get("/api/profiles")
def list_profiles():
    return jsonify([{k: p[k] for k in ("id", "name", "has_pin")} for p in diary.profiles()])


@app.post("/api/profiles")
def create_profile():
    body = request.get_json() or {}
    try:
        pid = diary.create_profile(body.get("name"), body.get("pin") or None)
    except ValueError as e:
        abort(400, str(e))
    session["profile"] = pid
    return session_info()


@app.get("/api/session")
def session_info():
    pid = _me()
    me = next((p for p in diary.profiles() if p["id"] == pid), None)
    return jsonify({"profile": me and {k: me[k] for k in ("id", "name", "has_pin")},
                    "system": state["system"], "model": state["model"], "style": state["emotion"] is not None,
                    "sentiment": state["sentiment"]})


@app.post("/api/session")
def sign_in():
    body = request.get_json() or {}
    attempts = state["attempts"]
    pid = body.get("profile", "")
    if attempts.get(pid, 0) >= 5 and time.time() - state["locked"].get(pid, 0) < 60:
        abort(429, "too many attempts; wait a minute")
    if not diary.check_pin(pid, body.get("pin")):
        attempts[pid] = attempts.get(pid, 0) + 1
        state["locked"][pid] = time.time()
        abort(403, "wrong PIN")
    attempts.pop(pid, None)
    session["profile"] = pid
    return session_info()


@app.delete("/api/session")
def sign_out():
    session.pop("profile", None)
    return jsonify(ok=True)


@app.delete("/api/profiles/me")
def delete_me():
    pid = _require_me()
    diary.delete_profile(pid)
    session.pop("profile", None)
    return jsonify(ok=True)


# Diary

@app.get("/api/status")
def status():
    return jsonify({"system": state["system"], "model": state["model"], "style": state["emotion"] is not None,
                    "sentiment": state["sentiment"], "ready": READY.is_set()})


@app.post("/api/transcribe")
def transcribe():
    _require_me()
    upload = request.files.get("audio")
    if upload is None:
        abort(400, "no audio")
    with tempfile.TemporaryDirectory() as tmp:
        raw, wav = Path(tmp) / "input", Path(tmp) / "entry.wav"
        upload.save(raw)
        convert(raw, wav)
        audio = load(wav)
    duration = len(audio) / 16000
    if not READY.wait(timeout=300):
        abort(503, "the speech model is still loading; try again in a minute")
    if state["load_error"]:
        abort(503, f"the speech model failed to load: {state['load_error']}")
    text = state["recognizer"].transcribe(audio)
    style = None
    if state["emotion"] is not None:
        from echo.emotion import predict
        style = str(predict(state["emotion"], audio))
    senti = sentiment.sentiment(text) if state["sentiment"] and text else None
    token = uuid.uuid4().hex
    state["pending"] = {token: (audio, text, style, senti, _me())}  # one unsaved entry at a time
    return jsonify({"token": token, "asr_text": text, "style": style, "sentiment": senti,
                    "duration": round(duration, 1),
                    "warning": None if MIN_S <= duration <= MAX_S
                    else f"Entries should be 5 to 20 seconds; this one is {duration:.1f} s."})


@app.post("/api/entries")
def create_entry():
    pid = _require_me()
    body = request.get_json()
    pending = state["pending"].get(body.get("token"))
    if pending is None or pending[4] != pid:
        abort(404, "nothing to save")
    state["pending"].pop(body.get("token"))
    audio, text, style, senti, _ = pending
    entry_id = diary.save(audio, text, state["system"], style=style, sentiment=senti, profile=pid)
    if body.get("transcript") is not None and body["transcript"] != text:
        diary.update(entry_id, body["transcript"])
    diary.log_event(entry_id, "saved")
    _app_event("saved")
    return jsonify(diary.get(entry_id))


@app.get("/api/entries")
def list_entries():
    return jsonify(diary.entries(_require_me()))


@app.put("/api/entries/<entry_id>")
def edit_entry(entry_id):
    _own(entry_id)
    diary.update(entry_id, request.get_json()["transcript"])
    _app_event("edited")
    return jsonify(diary.get(entry_id))


@app.post("/api/entries/<entry_id>/event")
def entry_event(entry_id):
    _own(entry_id)
    event = request.get_json().get("event")
    if event not in ("replayed",):
        abort(400)
    diary.log_event(entry_id, event)
    _app_event(event)
    return jsonify(ok=True)


@app.delete("/api/entries/<entry_id>")
def delete_entry(entry_id):
    _own(entry_id)
    diary.delete(entry_id)
    _app_event("deleted")
    return jsonify(ok=True)


@app.get("/api/entries/<entry_id>/audio")
def entry_audio(entry_id):
    _own(entry_id)
    return send_file(diary.audio_path(entry_id), mimetype="audio/wav")


@app.get("/api/export")
def export():
    """The signed-in person's diary as a UTF-8 text file: date, length, transcript."""
    pid = _require_me()
    me = next(p for p in diary.profiles() if p["id"] == pid)
    out = [f"ECHO diary: {me['name']}", ""]
    for e in reversed(diary.entries(pid)):
        out += [f"{e['created']}  ({e['duration']} s)", e["transcript"], ""]
    return Response("\n".join(out), mimetype="text/plain; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=echo-diary.txt"})


# Collection: new read-speech speakers for training (partition train, source "read").

def _next_reader():
    """The lowest R## not yet used in the manifest, the collect folders or the consent key."""
    used = set()
    manifest = paths.MANIFEST_DIR / "diary_manifest.csv"
    if manifest.exists():
        used |= {r["speaker_id"] for r in csv.DictReader(open(manifest, encoding="utf-8"))}
    if COLLECT_DIR.exists():
        used |= {d.name for d in COLLECT_DIR.iterdir() if d.is_dir()}
    if CONSENT_KEY.exists():
        used |= {r["speaker_id"] for r in csv.DictReader(open(CONSENT_KEY, encoding="utf-8"))}
    n = 1 + max((int(u[1:]) for u in used if re.fullmatch(r"R\d\d", u)), default=0)
    return f"R{n:02d}"


def _collect_state(rid):
    return json.loads((COLLECT_DIR / rid / "session.json").read_text(encoding="utf-8"))


def _collect_write(rid, st):
    """session.json, and the segments and transcription sheet that 03b_register_clips.py reads."""
    folder = COLLECT_DIR / rid
    (folder / "session.json").write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(folder / f"{rid}_segments.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["clip_id", "source_recording", "start", "end", "duration"])
        for c in st["clips"]:
            w.writerow([c["clip_id"], f"collect/{rid}/{c['clip_id']}.wav", 0, c["duration"], c["duration"]])
    with open(folder / f"{rid}_transcription_sheet.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["clip_id", "text", "notes"])
        for c in st["clips"]:
            w.writerow([c["clip_id"], "" if c.get("dropped") else c["text"],
                        "dropped by the speaker" if c.get("dropped") else c.get("notes", "")])


def _collect_me():
    rid = session.get("collect")
    if not rid or not (COLLECT_DIR / rid / "session.json").exists():
        abort(409, "no collection session; start again from the first step")
    return rid


def _check_text(text, duration):
    """Notes for the listening check: digits (numbers are written as words) and an unusual
    speaking rate, in letters per second of the whole clip."""
    notes = []
    if re.search(r"[0-9\u0660-\u0669]", text):
        notes.append("CHECK digits")
    letters = len(re.findall(r"[\u0621-\u064aA-Za-z]", text))
    rate = letters / duration if duration else 0
    if not 5 <= rate <= 20:
        notes.append(f"CHECK rate {rate:.1f} letters/s")
    return "; ".join(notes)


@app.get("/collect")
def collect_page():
    return send_file(STATIC / "collect.html")


@app.post("/api/collect/start")
def collect_start():
    body = request.get_json() or {}
    name = (body.get("name") or "").strip()
    if not name or not body.get("agree") or not body.get("new_speaker"):
        abort(400, "a name and both agreements are needed")
    with COLLECT_LOCK:
        rid = _next_reader()
        (COLLECT_DIR / rid).mkdir(parents=True)
        CONSENT_KEY.parent.mkdir(parents=True, exist_ok=True)
        new = not CONSENT_KEY.exists()
        with open(CONSENT_KEY, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["speaker_id", "name", "time", "consent_version", "language"])
            w.writerow([rid, name, time.strftime("%Y-%m-%d %H:%M:%S"), CONSENT_VERSION, body.get("lang", "")])
        _collect_write(rid, {"speaker_id": rid, "started": time.time(), "consent_version": CONSENT_VERSION,
                             "written": "", "clips": [], "finished": None})
    session["collect"] = rid
    return jsonify({"id": rid})


@app.get("/api/collect/state")
def collect_get():
    rid = session.get("collect")
    if not rid or not (COLLECT_DIR / rid / "session.json").exists():
        return jsonify({"id": None})
    st = _collect_state(rid)
    return jsonify({"id": rid, "written": st["written"],
                    "clips": [{k: c[k] for k in ("clip_id", "text", "duration")} for c in st["clips"] if not c.get("dropped")]})


@app.post("/api/collect/text")
def collect_text():
    rid = _collect_me()
    with COLLECT_LOCK:
        st = _collect_state(rid)
        st["written"] = (request.get_json() or {}).get("text", "")
        _collect_write(rid, st)
    return jsonify(ok=True)


@app.post("/api/collect/clip")
def collect_clip():
    rid = _collect_me()
    upload, text = request.files.get("audio"), " ".join((request.form.get("text") or "").split())
    if upload is None or not text:
        abort(400, "a recording and its text are needed")
    with tempfile.TemporaryDirectory() as tmp:
        raw, wav = Path(tmp) / "input", Path(tmp) / "clip.wav"
        upload.save(raw)
        convert(raw, wav)
        duration = round(len(load(wav)) / 16000, 2)
        if not MIN_S <= duration <= MAX_S:
            abort(400, f"each sentence must take 5 to 20 seconds; this one took {duration:.1f} s")
        with COLLECT_LOCK:
            st = _collect_state(rid)
            clip_id = f"{rid}_{len(st['clips']) + 1:04d}"
            dst = COLLECT_DIR / rid / f"{clip_id}.wav"
            if dst.exists():
                abort(409, f"{clip_id} already exists")
            dst.write_bytes(wav.read_bytes())
            st["clips"].append({"clip_id": clip_id, "text": text, "duration": duration,
                                "notes": _check_text(text, duration), "time": time.time()})
            _collect_write(rid, st)
    return jsonify({"clip_id": clip_id, "duration": duration})


@app.post("/api/collect/drop")
def collect_drop():
    """The speaker takes back a kept sentence: its row is emptied, so registration excludes it."""
    rid = _collect_me()
    clip_id = (request.get_json() or {}).get("clip_id")
    with COLLECT_LOCK:
        st = _collect_state(rid)
        for c in st["clips"]:
            if c["clip_id"] == clip_id:
                c["dropped"] = True
        _collect_write(rid, st)
    return jsonify(ok=True)


@app.post("/api/collect/finish")
def collect_finish():
    rid = _collect_me()
    with COLLECT_LOCK:
        st = _collect_state(rid)
        st["finished"] = time.time()
        _collect_write(rid, st)
    session.pop("collect", None)
    kept = [c for c in st["clips"] if not c.get("dropped")]
    return jsonify({"id": rid, "clips": len(kept), "seconds": round(sum(c["duration"] for c in kept), 1)})


# Free speech: new speakers talk freely; the person running the session types each clip's transcript
# from the audio. Partition train, source "free" (F##), never validation or test.

def _next_talker():
    """The lowest F## not yet used in the manifest, the talk folders or the consent key."""
    used = set()
    manifest = paths.MANIFEST_DIR / "diary_manifest.csv"
    if manifest.exists():
        used |= {r["speaker_id"] for r in csv.DictReader(open(manifest, encoding="utf-8"))}
    if TALK_DIR.exists():
        used |= {d.name for d in TALK_DIR.iterdir() if d.is_dir()}
    if TALK_KEY.exists():
        used |= {r["speaker_id"] for r in csv.DictReader(open(TALK_KEY, encoding="utf-8"))}
    n = 1 + max((int(u[1:]) for u in used if re.fullmatch(r"F\d\d", u)), default=0)
    return f"F{n:02d}"


def _talk_state(fid):
    if not re.fullmatch(r"F\d\d", fid or "") or not (TALK_DIR / fid / "session.json").exists():
        abort(404, "no such session")
    return json.loads((TALK_DIR / fid / "session.json").read_text(encoding="utf-8"))


def _talk_write(fid, st):
    """session.json, and the segments and transcription sheet that 03b_register_clips.py reads.
    A clip is "pending" until its transcript is typed, then "done", or "excluded" with a reason;
    only done clips carry text in the sheet, so registration excludes the others."""
    folder = TALK_DIR / fid
    (folder / "session.json").write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(folder / f"{fid}_segments.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["clip_id", "source_recording", "start", "end", "duration"])
        for c in st["clips"]:
            w.writerow([c["clip_id"], f"talk/{fid}/{c['clip_id']}.wav", 0, c["duration"], c["duration"]])
    with open(folder / f"{fid}_transcription_sheet.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["clip_id", "text", "notes"])
        for c in st["clips"]:
            note = {"done": c.get("notes", ""), "pending": "no transcript yet"}.get(c["status"], c.get("reason", ""))
            w.writerow([c["clip_id"], c["text"] if c["status"] == "done" else "", note])


def _talk_public(c):
    return {k: c.get(k) for k in ("clip_id", "recording", "duration", "status", "text", "reason", "notes")}


@app.get("/talk")
def talk_page():
    return send_file(STATIC / "talk.html")


@app.post("/api/talk/start")
def talk_start():
    body = request.get_json() or {}
    name, student = (body.get("name") or "").strip(), (body.get("student_id") or "").strip()
    if not name or not student or not body.get("agree") or not body.get("new_speaker"):
        abort(400, "a name, a student ID and both agreements are needed")
    with COLLECT_LOCK:
        fid = _next_talker()
        (TALK_DIR / fid).mkdir(parents=True)
        TALK_KEY.parent.mkdir(parents=True, exist_ok=True)
        new = not TALK_KEY.exists()
        with open(TALK_KEY, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["speaker_id", "name", "student_id", "time", "consent_version", "language"])
            w.writerow([fid, name, student, time.strftime("%Y-%m-%d %H:%M:%S"), TALK_CONSENT, body.get("lang", "")])
        _talk_write(fid, {"speaker_id": fid, "started": time.time(), "consent_version": TALK_CONSENT,
                          "clips": [], "finished": None})
    session["talk"] = fid
    return jsonify({"id": fid})


@app.get("/api/talk/state")
def talk_get():
    """The open session of this browser, and every clip still waiting for a transcript."""
    fid = session.get("talk")
    open_ = fid if fid and (TALK_DIR / fid / "session.json").exists() else None
    clips = [_talk_public(c) for c in _talk_state(open_)["clips"]] if open_ else []
    waiting = []
    if TALK_DIR.exists():
        for d in sorted(TALK_DIR.iterdir()):
            if (d / "session.json").exists():
                st = json.loads((d / "session.json").read_text(encoding="utf-8"))
                waiting += [{"speaker_id": d.name, **_talk_public(c)} for c in st["clips"] if c["status"] == "pending"]
    return jsonify({"id": open_, "clips": clips, "waiting": waiting})


@app.post("/api/talk/clip")
def talk_clip():
    """One recording of 5 s to 3 minutes, saved as clips of 5 to 20 s that wait for a transcript.
    Up to 20 s it is one clip, as recorded; a longer one is cut at its pauses."""
    fid = session.get("talk")
    if not fid or not (TALK_DIR / fid / "session.json").exists():
        abort(409, "no talk session; start again from the first step")
    upload = request.files.get("audio")
    if upload is None:
        abort(400, "no recording")
    with tempfile.TemporaryDirectory() as tmp:
        raw, wav = Path(tmp) / "input", Path(tmp) / "clip.wav"
        upload.save(raw)
        convert(raw, wav)
        audio = load(wav)
    seconds = len(audio) / SAMPLE_RATE
    if not MIN_S <= seconds <= TALK_MAX_S + 2:  # the page stops at 3 minutes, give or take a moment
        abort(400, f"a recording must take 5 seconds to 3 minutes; this one took {seconds:.1f} s")
    bounds = [(0, len(audio))] if seconds <= MAX_S else split_at_pauses(audio)
    if not bounds:
        abort(400, "there is too little speech in this recording")
    with COLLECT_LOCK:
        st = _talk_state(fid)
        recording = 1 + max((c.get("recording", i) for i, c in enumerate(st["clips"], 1)), default=0)
        new = []
        for start, end in bounds:
            clip_id = f"{fid}_{len(st['clips']) + len(new) + 1:04d}"
            if (TALK_DIR / fid / f"{clip_id}.wav").exists():
                abort(409, f"{clip_id} already exists")
            new.append({"clip_id": clip_id, "recording": recording, "start": round(start / SAMPLE_RATE, 2),
                        "duration": round((end - start) / SAMPLE_RATE, 2), "status": "pending", "text": "", "time": time.time()})
        for c, (start, end) in zip(new, bounds):
            sf.write(TALK_DIR / fid / f"{c['clip_id']}.wav", audio[start:end], SAMPLE_RATE, subtype="PCM_16")
        st["clips"] += new
        _talk_write(fid, st)
    return jsonify({"clips": [_talk_public(c) for c in new]})


@app.get("/api/talk/audio/<clip_id>")
def talk_audio(clip_id):
    fid = clip_id.split("_")[0]
    if not any(c["clip_id"] == clip_id for c in _talk_state(fid)["clips"]):
        abort(404)
    return send_file(TALK_DIR / fid / f"{clip_id}.wav", mimetype="audio/wav")


@app.post("/api/talk/text")
def talk_text():
    """The transcript of one clip, typed from the audio, or "exclude" with a reason. Saving again
    replaces it, so an excluded clip can still get a transcript."""
    body = request.get_json() or {}
    clip_id, action = body.get("clip_id", ""), body.get("action", "save")
    text, reason = " ".join((body.get("text") or "").split()), " ".join((body.get("reason") or "").split())
    if action == "save" and not text:
        abort(400, "type the transcript, or exclude the clip")
    if action == "exclude" and not reason:
        abort(400, "give a reason for excluding the clip")
    fid = clip_id.split("_")[0]
    with COLLECT_LOCK:
        st = _talk_state(fid)
        clip = next((c for c in st["clips"] if c["clip_id"] == clip_id), None)
        if clip is None:
            abort(404, "no such clip")
        if action == "save":
            clip.update(status="done", text=text, notes=_check_text(text, clip["duration"]), reason="", typed=time.time())
        elif action == "exclude":
            clip.update(status="excluded", text="", notes="", reason=reason)
        else:
            abort(400, "unknown action")
        _talk_write(fid, st)
    return jsonify(_talk_public(clip))


@app.post("/api/talk/finish")
def talk_finish():
    fid = session.pop("talk", None)
    if not fid or not (TALK_DIR / fid / "session.json").exists():
        return jsonify({"id": None, "clips": 0, "seconds": 0, "pending": 0})
    with COLLECT_LOCK:
        st = _talk_state(fid)
        st["finished"] = time.time()
        _talk_write(fid, st)
    kept = [c for c in st["clips"] if c["status"] != "excluded"]
    return jsonify({"id": fid, "clips": len(kept), "seconds": round(sum(c["duration"] for c in kept), 1),
                    "pending": sum(c["status"] == "pending" for c in st["clips"])})


# Study mode

def _study_plan():
    try:
        return study.read_plan(STUDY_DIR, study.ITEMS_PER_PERSON)
    except (OSError, ValueError):
        abort(409, "Missing or invalid paired validation plan")


def _require_tester(code):
    if code not in STUDY_CODES or code not in _study_consented():
        abort(403, "An active study code and consent are required")


def _plan():
    plan = _study_plan()
    clips = {c["clip_id"]: c for c in corpus.diary_clips("val", sources=("public",))}
    preds = {}
    for system in ("A", "C"):
        f = paths.PREDICTIONS_DIR / f"{system}_val.json"
        if not f.exists():
            abort(409, "Missing study validation predictions")
        saved = json.loads(f.read_text(encoding="utf-8"))
        if saved.get("meta", {}).get("partition") != "val" or saved["meta"].get("system") != system:
            abort(409, "Unexpected study validation predictions")
        preds[system] = saved["predictions"]
    return plan, clips, preds


def _item(participant, index):
    plan, clips, preds = _plan()
    items = plan["participants"].get(participant)
    if items is None or not 0 <= index < len(items):
        abort(404)
    item = items[index]
    if item["clip_id"] not in clips or item["clip_id"] not in preds[item["system"]]:
        abort(409, "Missing study validation clip or draft")
    return item, clips[item["clip_id"]], preds[item["system"]][item["clip_id"]], len(items)


def _study_consented():
    if not STUDY_KEY.exists():
        return set()
    with STUDY_KEY.open(encoding="utf-8") as f:
        return {r["participant"] for r in csv.DictReader(f) if r["participant"] in STUDY_CODES}


@app.get("/study")
def study_page():
    return send_file(STATIC / "study.html")


@app.get("/api/study")
def study_overview():
    """Progress only until the two consented participants have finished."""
    plan, consented = _study_plan(), _study_consented()
    try:
        log = study.read_log(STUDY_DIR, plan)
        tasks = study.read_tasks(STUDY_DIR)
    except ValueError:
        abort(409, "Check the study log and task checklist against the plan")
    people = []
    for code in STUDY_CODES:
        total = len(plan["participants"][code])
        done = {r["index"] for r in log if r["participant"] == code}
        progress = next((i for i in range(total) if i not in done), total)
        people.append({"code": code, "consented": code in consented, "total": total,
                       "corrected": progress, "tasks": tasks.get(code)})
    report = study.evaluate(plan, log, tasks) if all(p["consented"] for p in people) else None
    summary = {s: {k: values[k] for k in ("items", "sec_per_audio_min", "replays_per_item")}
               for s, values in report["systems"].items()} if report else {}
    counts = {t: sum(row[t] for row in tasks.values()) for t in STUDY_TASKS}
    return jsonify({"participants": people, "summary": summary, "tasks_done": counts, "tasks_recorded": len(tasks)})


@app.post("/api/study/consent")
def study_consent():
    body = request.get_json() or {}
    code, name = body.get("code", ""), " ".join((body.get("name") or "").split())
    plan = _study_plan()
    if code not in STUDY_CODES or code not in plan["participants"]:
        abort(404, "unknown participant code")
    if not name or not body.get("agree"):
        abort(400, "a name and the agreement are needed")
    with COLLECT_LOCK:
        if code not in _study_consented():
            STUDY_KEY.parent.mkdir(parents=True, exist_ok=True)
            new = not STUDY_KEY.exists()
            with open(STUDY_KEY, "a", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                if new:
                    w.writerow(["participant", "name", "time", "consent_version", "language"])
                w.writerow([code, name, time.strftime("%Y-%m-%d %H:%M:%S"), STUDY_CONSENT, body.get("lang", "")])
    return jsonify(ok=True)


@app.post("/api/study/<participant>/observe")
def study_observe(participant):
    _require_tester(participant)
    session["study_code"] = participant
    return jsonify(ok=True)


@app.delete("/api/study/observe")
def study_stop_observing():
    session.pop("study_code", None)
    return jsonify(ok=True)


@app.post("/api/study/<participant>/tasks")
def study_tasks(participant):
    """Keep facilitator notes private, including when only ticks are updated."""
    _require_tester(participant)
    body = request.get_json() or {}
    if (not isinstance(body, dict) or not all(type(body.get(k)) is bool for k in STUDY_TASKS)
            or not isinstance(body.get("notes", ""), str)):
        abort(400, "Complete all task checkboxes")
    ticks = {k: body[k] for k in STUDY_TASKS}
    with COLLECT_LOCK:
        f = STUDY_DIR / "tasks.json"
        tasks = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        previous = tasks.get(participant, {}).get("notes", "")
        tasks[participant] = {**ticks, "notes": body.get("notes", "").strip() or previous, "time": time.time()}
        STUDY_DIR.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(tasks, ensure_ascii=False, indent=1), encoding="utf-8")
    session.pop("study_code", None)
    return jsonify(ticks)


@app.get("/api/study/events")
def study_events():
    """Only matching study profiles generate hints. Historical unscoped events are ignored."""
    code = request.args.get("code")
    _require_tester(code)
    if code != session.get("study_code"):
        abort(403, "No active task session for this participant")
    since = request.args.get("since", type=float)
    if since is None:
        abort(400, "Task start time is required")
    f = STUDY_DIR / "app_events.jsonl"
    counts = {}
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            e = json.loads(line)
            if e.get("participant") == code and e["time"] >= since:
                counts[e["event"]] = counts.get(e["event"], 0) + 1
    return jsonify(counts)


@app.get("/api/study/<participant>/<int:index>")
def study_item(participant, index):
    _require_tester(participant)
    item, clip, text, total = _item(participant, index)
    return jsonify({"index": index, "total": total, "text": text, "duration": clip["duration"],
                    "audio": f"/api/study/{participant}/{index}/audio"})  # system stays hidden


@app.get("/api/study/<participant>/<int:index>/audio")
def study_audio(participant, index):
    _require_tester(participant)
    _, clip, _, _ = _item(participant, index)
    return send_file(clip["wav_path"], mimetype="audio/wav")


@app.post("/api/study/<participant>/<int:index>")
def study_submit(participant, index):
    _require_tester(participant)
    item, clip, text, _ = _item(participant, index)
    body = request.get_json()
    if not isinstance(body, dict):
        abort(400, "Invalid study correction")
    try:
        study.validate_response(body.get("seconds"), body.get("replays", 0), body.get("final_text"))
    except ValueError as exc:
        abort(400, str(exc))
    record = {"time": time.time(), "participant": participant, "index": index,
              "clip_id": item["clip_id"], "system": item["system"],
              "audio_seconds": clip["duration"], "edit_seconds": float(body["seconds"]),
              "replays": int(body.get("replays", 0)), "asr_text": text,
              "final_text": body["final_text"]}
    STUDY_DIR.mkdir(parents=True, exist_ok=True)
    with open(STUDY_DIR / "log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return jsonify(ok=True)


def _adapter_dir(system):
    """The frozen adapter of a system. configs/frozen*.json record the laptop path; when that path does
    not exist here (the container), the same run is looked up under this machine's checkpoints folder."""
    sel = selected().get(system)
    if not sel:
        return None
    recorded = sel.get("adapter_dir")
    if recorded and Path(recorded).exists():
        return recorded
    local = paths.CHECKPOINTS_DIR / sel["run"] / "best"
    return str(local) if local.exists() else recorded


def _load(system, adapter):
    """Load the recognizer, the About drafts and the vocal-style model, then set READY."""
    try:
        start = time.time()
        print(f"Loading system {system}, {model_name(system)}" + (f", adapter {adapter}" if adapter else "") + " ...",
              flush=True)
        state["recognizer"] = Recognizer(system, adapter)
        try:
            _samples()  # the About drafts of a new system are decoded once, here, not while a visitor waits
        except Exception as e:  # noqa: BLE001  (About then says the validation transcripts are missing)
            print(f"About samples not prepared: {e}", flush=True)
        if EMOTION_MODEL.exists():
            import joblib

            from echo.emotion import _features_for
            state["emotion"] = joblib.load(EMOTION_MODEL)
            _features_for(state["emotion"], np.zeros(SAMPLE_RATE, dtype=np.float32))  # load its encoder now
        print(f"Model ready in {time.time() - start:.0f} s.", flush=True)
    except Exception as e:  # noqa: BLE001  (the pages stay up and say why transcription is unavailable)
        state["load_error"] = f"{type(e).__name__}: {e}"
        print(f"ERROR loading the model: {state['load_error']}", flush=True)
    finally:
        READY.set()


def _writable_root():
    """Keep paths.WRITE_ROOT if the app can write there; otherwise (for example a container started
    without an /out mount on a read-only filesystem) write under the temporary folder and say so."""
    global STUDY_DIR, COLLECT_DIR, CONSENT_KEY, STUDY_KEY, TALK_DIR, TALK_KEY
    try:
        paths.DIARY_DIR.mkdir(parents=True, exist_ok=True)
        probe = paths.DIARY_DIR / f".write-test-{os.getpid()}"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        return
    except OSError as e:
        root = Path(tempfile.gettempdir()) / "echo-out"
        print(f"WARNING: cannot write to {paths.DIARY_DIR} ({e}). Writing to {root} instead; "
              "it is lost when the app stops.", flush=True)
    paths.WRITE_ROOT, paths.DIARY_DIR = root, root / "diary"
    STUDY_DIR, COLLECT_DIR, TALK_DIR = root / "study", root / "collect", root / "talk"
    CONSENT_KEY, STUDY_KEY = root / "consent" / "collect_key.csv", root / "consent" / "study_key.csv"
    TALK_KEY = root / "consent" / "talk_key.csv"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", default=APP_SYSTEM)
    ap.add_argument("--adapter", help="default: the system's frozen adapter")
    ap.add_argument("--sentiment", action="store_true")
    ap.add_argument("--host", default=os.environ.get("ECHO_HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("ECHO_PORT", "5000")))
    args = ap.parse_args()
    system = args.system
    adapter = args.adapter or _adapter_dir(system)
    state["system"], state["model"] = system, model_name(system)
    if args.sentiment:
        if not sentiment.available():
            sys.exit(f"STOP: {sentiment.MODEL} is not in the local cache.")
        state["sentiment"] = True
    _writable_root()
    app.secret_key = _secret_key()
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
    if paths.INPUT_DIR is not None:
        n = len(_input_files())
        print(f"Input folder {paths.INPUT_DIR}: {n} audio file(s)" + ("" if n else "; the bundled clips remain available"),
              flush=True)
    print(f"Writing diary entries to {paths.DIARY_DIR}", flush=True)
    threading.Thread(target=_load, args=(system, adapter), daemon=True).start()
    print(f"Serving ECHO on http://{args.host}:{args.port}/ (the model loads in the background)", flush=True)
    app.run(host=args.host, port=args.port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
