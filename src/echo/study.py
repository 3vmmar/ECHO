"""Validation and anonymous, paired summaries for the formative correction study."""

import json
import math

from echo.scoring.align import edit_counts

CODES = ("U1", "U2")
ITEMS_PER_PERSON = 10
TASKS = ("edit", "save", "replay", "delete")


def validate_plan(plan, expected_items=None):
    participants = plan.get("participants", {}) if isinstance(plan, dict) else {}
    if not isinstance(participants, dict) or not all(isinstance(participants.get(c), list) for c in CODES):
        raise ValueError("Missing study pair")
    first, second = (participants[c] for c in CODES)
    if (plan.get("partition") != "val" or not first or len(first) % 2 or len(first) != len(second)
            or (expected_items is not None and len(first) != expected_items)):
        raise ValueError("Expected two equally sized, balanced validation lists")
    seen = set()
    for i, (a, b) in enumerate(zip(first, second)):
        if not isinstance(a, dict) or not isinstance(b, dict):
            raise ValueError("Malformed study item")
        cid = a.get("clip_id")
        if (not isinstance(cid, str) or not cid.strip() or cid in seen or cid != b.get("clip_id")
                or (a.get("system"), b.get("system")) != ("AC"[i % 2], "CA"[i % 2])):
            raise ValueError("Expected unique, counterbalanced A/C clips in the planned order")
        seen.add(cid)
    return plan


def read_plan(folder, expected_items=None):
    return validate_plan(json.loads((folder / "plan.json").read_text(encoding="utf-8")), expected_items)


def validate_response(seconds, replays, text):
    if (type(seconds) not in (float, int) or not math.isfinite(seconds) or seconds <= 0
            or type(replays) is not int or replays < 0 or not isinstance(text, str) or not text.strip()):
        raise ValueError("Expected positive seconds, a nonnegative replay count and a correction")


def read_log(folder, plan):
    """Keep the last submission per planned item. Reject conflicting or malformed records."""
    path = folder / "log.jsonl"
    if not path.exists():
        return []
    last, durations = {}, {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if not isinstance(r, dict) or "participant" not in r:
            raise ValueError("Malformed study record")
        code, i = r["participant"], r.get("index")
        if code not in CODES:
            continue
        items = plan["participants"][code]
        if type(i) is not int or not 0 <= i < len(items) or any(
                r.get(k) != items[i][k] for k in ("clip_id", "system")):
            raise ValueError("Logged correction does not match the plan")
        validate_response(r.get("edit_seconds"), r.get("replays"), r.get("final_text"))
        duration = r.get("audio_seconds")
        if (not isinstance(r.get("asr_text"), str) or type(duration) not in (int, float)
                or not math.isfinite(duration) or duration <= 0
                or durations.setdefault(r["clip_id"], duration) != duration):
            raise ValueError("Invalid draft or inconsistent paired audio duration")
        last[code, i] = r
    return list(last.values())


def read_tasks(folder):
    """Only observed Boolean ticks. Missing fields are never counted as task failures."""
    path = folder / "tasks.json"
    tasks = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if not isinstance(tasks, dict):
        raise ValueError("Malformed task checklist")
    return {code: {key: row[key] for key in TASKS} for code in CODES
            if isinstance(row := tasks.get(code), dict) and all(type(row.get(k)) is bool for k in TASKS)}


def evaluate(plan, log, tasks):
    """Aggregate validated read_log/read_tasks outputs only when both sessions are complete."""
    validate_plan(plan)
    expected = {(c, i, item["clip_id"], item["system"]) for c in CODES
                for i, item in enumerate(plan["participants"][c])}
    if (set(tasks) != set(CODES) or len(log) != len(expected)
            or {(r["participant"], r["index"], r["clip_id"], r["system"]) for r in log} != expected):
        return None
    systems = {}
    for system in ("A", "C"):
        rows = [r for r in log if r["system"] == system]
        seconds = sum(r["edit_seconds"] for r in rows)
        audio = sum(r["audio_seconds"] for r in rows)
        replays = sum(r["replays"] for r in rows)
        edits = sum(sum(edit_counts(r["asr_text"].split(), r["final_text"].split())) for r in rows)
        words = sum(len(r["final_text"].split()) for r in rows)
        systems[system] = {
            "items": len(rows), "audio_seconds": round(audio, 6), "edit_seconds": round(seconds, 6),
            "sec_per_audio_min": round(60 * seconds / audio, 4),
            "replays": replays, "replays_per_item": round(replays / len(rows), 4),
            "word_edits": edits, "final_words": words, "word_edits_per_final_word": round(edits / words, 4),
        }
    return {
        "partition": "val", "testers": len(CODES), "paired_clips": len(log) // 2,
        "corrections": len(log), "systems": systems,
        "tasks_unaided": {k: sum(tasks[c][k] for c in CODES) for k in TASKS},
        "interpretation": "Formative only. Total correction seconds per audio minute. "
                          "Whitespace-token edit distance from draft to participant text measures editing burden, "
                          "not transcription accuracy. Task counts reflect facilitator ticks only.",
    }
