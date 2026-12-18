"""Local diary storage under ECHO_DATA/diary.

Interface
- save(audio, asr_text, system, style=None, sentiment=None, profile=None): the
  new entry id. Stores the 16 kHz audio and keeps the original ASR text; the
  transcript starts as the ASR text. profile is the owner's profile id.
- update(entry_id, transcript): store an edited transcript; the ASR text is
  kept unchanged beside it.
- log_event(entry_id, event): record an app action (replay, edit, save) for
  the usability study.
- entries(profile=None): saved entries, newest first; only that profile's
  entries when profile is given.
- get(entry_id): one entry.
- audio_path(entry_id): the entry's WAV file.
- delete(entry_id): remove the audio file and its record permanently.

Profiles let several people keep separate diaries on one computer.
- profiles(): [{"id", "name", "has_pin", "created"}], oldest first.
- create_profile(name, pin=None): the new profile id. A PIN of 4 to 8 digits is
  stored only as a salted PBKDF2 hash.
- check_pin(profile_id, pin): True if the profile has no PIN or the PIN matches.
- delete_profile(profile_id): remove the profile and all of its entries permanently.
"""

import hashlib
import hmac
import json
import os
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


def save(audio, asr_text, system, style=None, sentiment=None, profile=None):
    entry_id = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S") + uuid.uuid4().hex[:6]
    sf.write(audio_path(entry_id), audio, SAMPLE_RATE, subtype="PCM_16")
    entry = {"id": entry_id, "profile": profile, "created": _now(), "updated": None, "system": system,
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


def entries(profile=None):
    items = [json.loads(p.read_text(encoding="utf-8")) for p in _dir().glob("*.json")
             if p.name != "profiles.json"]
    if profile is not None:
        items = [e for e in items if e.get("profile") == profile]
    return sorted(items, key=lambda e: e["id"], reverse=True)


def delete(entry_id):
    rec, wav = _record_path(entry_id), audio_path(entry_id)
    if not rec.exists():
        raise FileNotFoundError(entry_id)
    wav.unlink(missing_ok=True)
    rec.unlink()


# Profiles

PIN_ITERATIONS = 200_000


def _profiles_path():
    return _dir() / "profiles.json"


def _read_profiles():
    f = _profiles_path()
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []


def _write_profiles(items):
    _profiles_path().write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")


def _hash_pin(pin, salt):
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(salt), PIN_ITERATIONS).hex()


def profiles():
    return [{"id": p["id"], "name": p["name"], "has_pin": bool(p.get("pin_hash")), "created": p["created"]}
            for p in _read_profiles()]


def create_profile(name, pin=None):
    name = (name or "").strip()
    if not 1 <= len(name) <= 40:
        raise ValueError("name must be 1 to 40 characters")
    if pin and not (pin.isdigit() and 4 <= len(pin) <= 8):
        raise ValueError("PIN must be 4 to 8 digits")
    items = _read_profiles()
    if any(p["name"].casefold() == name.casefold() for p in items):
        raise ValueError("a profile with this name exists")
    profile = {"id": uuid.uuid4().hex[:12], "name": name, "created": _now(), "salt": None, "pin_hash": None}
    if pin:
        profile["salt"] = os.urandom(16).hex()
        profile["pin_hash"] = _hash_pin(pin, profile["salt"])
    _write_profiles(items + [profile])
    return profile["id"]


def check_pin(profile_id, pin):
    profile = next((p for p in _read_profiles() if p["id"] == profile_id), None)
    if profile is None:
        return False
    if not profile.get("pin_hash"):
        return True
    return bool(pin) and hmac.compare_digest(_hash_pin(pin, profile["salt"]), profile["pin_hash"])


def delete_profile(profile_id):
    items = _read_profiles()
    if not any(p["id"] == profile_id for p in items):
        raise FileNotFoundError(profile_id)
    for e in entries(profile_id):
        delete(e["id"])
    _write_profiles([p for p in items if p["id"] != profile_id])
