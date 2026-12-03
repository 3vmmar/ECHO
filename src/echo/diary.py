"""Local diary storage under ECHO_DATA/diary.

Interface
- save(audio, asr_text, system, style=None, sentiment=None): the new entry id.
  Stores the 16 kHz audio and keeps the original ASR text; the transcript
  starts as the ASR text.
- update(entry_id, transcript): store an edited transcript; the ASR text is
  kept unchanged beside it.
- log_event(entry_id, event): record an app action (replay, edit, save) for
  the usability study.
- entries(): saved entries, newest first.
- get(entry_id): one entry.
- audio_path(entry_id): the entry's WAV file.
- delete(entry_id): remove the audio file and its record permanently.
"""

import json
import uuid
from datetime import datetime, timezone

import soundfile as sf

from echo import paths

SAMPLE_RATE = 16000


def _dir():
    d = paths.DIARY_DIR
    d.mkdir(parents=True, exist_ok=True)
    return d


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _record_path(entry_id):
    if not entry_id.isalnum():
        raise ValueError("bad entry id")
    return _dir() / f"{entry_id}.json"


def audio_path(entry_id):
    _record_path(entry_id)
    return _dir() / f"{entry_id}.wav"


def _write(entry):
    _record_path(entry["id"]).write_text(json.dumps(entry, ensure_ascii=False, indent=1),
                                         encoding="utf-8")


def save(audio, asr_text, system, style=None, sentiment=None):
    entry_id = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S") + uuid.uuid4().hex[:6]
    sf.write(audio_path(entry_id), audio, SAMPLE_RATE, subtype="PCM_16")
    entry = {"id": entry_id, "created": _now(), "updated": None, "system": system,
             "duration": round(len(audio) / SAMPLE_RATE, 2), "asr_text": asr_text,
             "transcript": asr_text, "style": style, "sentiment": sentiment,
             "events": [{"time": _now(), "event": "created"}]}
    _write(entry)
    return entry_id


def get(entry_id):
    return json.loads(_record_path(entry_id).read_text(encoding="utf-8"))


def update(entry_id, transcript):
    entry = get(entry_id)
    entry["transcript"], entry["updated"] = transcript, _now()
    entry["events"].append({"time": _now(), "event": "edited"})
    _write(entry)


def log_event(entry_id, event):
    entry = get(entry_id)
    entry["events"].append({"time": _now(), "event": event})
    _write(entry)


def entries():
    items = [json.loads(p.read_text(encoding="utf-8")) for p in _dir().glob("*.json")]
    return sorted(items, key=lambda e: e["id"], reverse=True)


def delete(entry_id):
    rec, wav = _record_path(entry_id), audio_path(entry_id)
    if not rec.exists():
        raise FileNotFoundError(entry_id)
    wav.unlink(missing_ok=True)
    rec.unlink()
