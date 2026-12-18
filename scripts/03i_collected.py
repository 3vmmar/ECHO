"""Speech collected with the app's /collect and /talk pages: report, check and register it.

/collect (read speech): every speaker gets a read-speech ID (R03, R04, ...) and a folder
ECHO_DATA/collect/R##/ with one WAV per sentence (5 to 20 s, 16 kHz mono),
R##_segments.csv and R##_transcription_sheet.csv, whose text is the sentence the
speaker wrote and then read aloud. Names are only in ECHO_DATA/consent/collect_key.csv.

/talk (free speech): every speaker gets a free-speech ID (F01, F02, ...) and a folder
ECHO_DATA/talk/F##/ in the same format. The speaker talks freely and the person running
the session types each clip's transcript from the audio; a clip is "pending" until then,
or excluded with a reason. Names and student IDs are only in ECHO_DATA/consent/talk_key.csv.

Usage:
    python scripts/03i_collected.py
        One line per session: finished or not, clips kept, taken back or excluded, still
        waiting for a transcript, minutes, clips with a CHECK note, flags, registered.
    python scripts/03i_collected.py --check R03 R04 ...   (or --check all)
        Read speech only. Decodes each kept clip with the app's recognizer (C-T and its
        frozen adapter) and writes R##_check.csv beside the clips: duration, speaking
        rate, the transcript and its WER against the written text. A clip is flagged for
        listening when that WER is above 50% or the rate is outside 5 to 20 letters per
        second; flags are a listening aid only and never exclude a clip by themselves.
        After listening, correct the text in R##_transcription_sheet.csv to what was
        said, or empty it and give the reason in notes to exclude it.
        Free speech is never decoded: its transcript was typed from the audio and the
        model's output is not shown next to it. Its flags are the CHECK notes the app
        writes into F##_transcription_sheet.csv when a transcript is saved (digits, or a
        speaking rate outside 5 to 20 letters per second). The app rewrites that sheet
        whenever a clip of the session is saved, so correct it by hand only once no
        clip waits for a transcript.
    python scripts/03i_collected.py --register R03 F01 ... --annotator AA   (or all)
        Registers finished sessions that are not yet registered through
        03b_register_clips.py: partition train, data source "read" (environment
        "read-own") or "free" (environment "free-own"). A read session with flagged
        clips is registered only after --check ran and with --listened; a free session
        only when no clip waits for a transcript, and with --listened if any clip has a
        CHECK note. --listened states that the flagged clips were heard.

All of this touches training data only. Read and free speech never enter validation
or test, and only LoRA configurations whose extra_sources list "read" or "free" use them.
"""

import argparse
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from echo import paths  # noqa: E402

# ID letter: (folder, source_recording prefix, environment for 03b_register_clips.py)
KINDS = {"R": (paths.DATA_ROOT / "collect", "collect/", "read-own"),
         "F": (paths.DATA_ROOT / "talk", "talk/", "free-own")}
SYSTEM = "C-T"
FLAG_WER, RATE = 0.5, (5, 20)


def folder(sid):
    return KINDS[sid[0]][0] / sid


def sessions(ids):
    found = sorted(d.name for root, _, _ in KINDS.values() if root.exists()
                   for d in root.iterdir() if re.fullmatch(r"[RF]\d\d", d.name) and (d / "session.json").exists())
    if ids in (None, ["all"]):
        return found
    missing = [i for i in ids if i not in found]
    if missing:
        sys.exit(f"STOP: no collection session for {', '.join(missing)} in "
                 f"{' or '.join(str(root) for root, _, _ in KINDS.values())}.")
    return ids


def state(sid):
    return json.loads((folder(sid) / "session.json").read_text(encoding="utf-8"))


def kept(sid, st):
    """Clips that would be registered with a transcript, and the count taken back or excluded."""
    if sid[0] == "R":
        clips = [c for c in st["clips"] if not c.get("dropped")]
    else:
        clips = [c for c in st["clips"] if c["status"] != "excluded"]
    return clips, len(st["clips"]) - len(clips)


def pending(sid, st):
    return sum(c.get("status") == "pending" for c in st["clips"]) if sid[0] == "F" else 0


def sheet(sid):
    return list(csv.DictReader(open(folder(sid) / f"{sid}_transcription_sheet.csv", encoding="utf-8-sig")))


def registered():
    path = paths.MANIFEST_DIR / "diary_manifest.csv"
    rows = csv.DictReader(open(path, encoding="utf-8")) if path.exists() else []
    prefixes = tuple(p for _, p, _ in KINDS.values())
    return {r["speaker_id"] for r in rows if r["source_recording"].startswith(prefixes)}


def letters(text):
    return len(re.findall(r"[ء-يA-Za-z]", text))


def flags(sid, st):
    """Clips to listen to: from R##_check.csv for read speech, from the CHECK notes in the sheet for free speech."""
    if sid[0] == "F":
        return sum(bool(r["text"].strip()) and "CHECK" in r["notes"] for r in sheet(sid))
    check_csv = folder(sid) / f"{sid}_check.csv"
    if not check_csv.exists():
        return None
    return sum(r.get("flag") == "listen" for r in csv.DictReader(open(check_csv, encoding="utf-8")))


def report(ids):
    done = registered()
    print(f"{'id':5} {'state':9} {'kept':>4} {'out':>4} {'wait':>4} {'min':>5} {'notes':>5} {'flags':>5}  registered")
    for sid in ids:
        st = state(sid)
        clips, out = kept(sid, st)
        f = flags(sid, st)
        print(f"{sid:5} {'finished' if st['finished'] else 'open':9} {len(clips):4} {out:4} {pending(sid, st):4} "
              f"{sum(c['duration'] for c in clips) / 60:5.1f} {sum(bool(c.get('notes')) for c in clips):5} "
              f"{'-' if f is None else f:>5}  {'yes' if sid in done else 'no'}")


def check(ids):
    free = [s for s in ids if s[0] == "F"]
    for sid in free:
        print(f"{sid}: free speech is not decoded; its flags are the CHECK notes in the sheet. Skipped.")
    ids = [s for s in ids if s[0] == "R"]
    if not ids:
        return
    from echo.asr import Recognizer
    from echo.audio import load
    from echo.scoring import score
    frozen = {}
    for name in ("frozen.json", "frozen_addendum.json"):
        frozen.update(json.loads((paths.CONFIG_DIR / name).read_text(encoding="utf-8")).get("selected", {}))
    rec = Recognizer(SYSTEM, frozen[SYSTEM]["adapter_dir"])
    for rid in ids:
        rows = [r for r in sheet(rid) if r["text"].strip()]
        out = []
        for r in rows:
            audio = load(folder(rid) / f"{r['clip_id']}.wav")
            seconds = len(audio) / 16000
            hyp = rec.transcribe(audio)
            wer = score(r["text"], hyp).wer
            rate = letters(r["text"]) / seconds
            flag = "listen" if wer > FLAG_WER or not RATE[0] <= rate <= RATE[1] else ""
            out.append({"clip_id": r["clip_id"], "seconds": f"{seconds:.2f}", "letters_per_s": f"{rate:.1f}",
                        "wer": f"{wer:.3f}", "flag": flag, "text": r["text"], "transcript": hyp})
        with open(folder(rid) / f"{rid}_check.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(out[0]) if out else ["clip_id"])
            w.writeheader()
            w.writerows(out)
        flagged = [o["clip_id"] for o in out if o["flag"]]
        pooled = score([o["text"] for o in out], [o["transcript"] for o in out]).wer if out else float("nan")
        print(f"{rid}: {len(out)} clips, pooled WER {pooled:.1%} against the written text, "
              f"{len(flagged)} to listen to{': ' + ', '.join(flagged) if flagged else ''}")


def register(ids, annotator, listened):
    done = registered()
    script = Path(__file__).with_name("03b_register_clips.py")
    for sid in ids:
        st = state(sid)
        clips, _ = kept(sid, st)
        f = flags(sid, st)
        page = "/collect" if sid[0] == "R" else "/talk"
        if sid in done:
            print(f"{sid}: already registered, skipped.")
        elif not st["finished"]:
            print(f"{sid}: the session is still open, skipped. Finish it on {page} first.")
        elif pending(sid, st):
            print(f"{sid}: clips still waiting for a transcript: {pending(sid, st)}. Type them on /talk first. Skipped.")
        elif not clips:
            print(f"{sid}: no clips kept, skipped.")
        elif f is None:
            print(f"{sid}: run --check {sid} first, skipped.")
        elif f and not listened:
            print(f"{sid}: has flagged clips; listen to them, fix the sheet, then add --listened. Skipped.")
        else:
            subprocess.run([sys.executable, str(script), str(folder(sid)), sid, "--annotator", annotator,
                            "--environment", KINDS[sid[0]][2]], check=True)


ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--check", nargs="+", metavar="R##")
ap.add_argument("--register", nargs="+", metavar="R##|F##")
ap.add_argument("--annotator")
ap.add_argument("--listened", action="store_true")
args = ap.parse_args()
if args.check:
    check(sessions(args.check))
elif args.register:
    if not args.annotator:
        sys.exit("STOP: --register needs --annotator (the initials of who checked or typed the clips).")
    register(sessions(args.register), args.annotator, args.listened)
else:
    report(sessions(None))
