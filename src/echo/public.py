"""Public Egyptian Arabic datasets, converted to the ECHO spelling guide.

Public data is training-only (source "public", speaker IDs M01, M02, ...; see
echo.corpus). It never enters validation or test.

Interface
- mgb3_text(raw): an MGB-3 transcript rewritten to docs/transcription_guide.md:
  the "..." utterance separators and other dots are removed, brackets are
  removed, English words glued to Arabic are split off and lowercased, and the
  MGB hesitation spellings are mapped to ours (آ -> اا, آم -> امم). Everything
  else, including word fragments at segment edges, is kept as transcribed.
  "ام" is left alone because it may be the word أم.
- chars_per_second(text, duration): the speaking rate used to flag segments
  whose transcript does not match the length of the audio.
"""

import re

HESITATIONS = {"آ": "اا", "آم": "امم"}
_ARABIC = "؀-ۿ"


def mgb3_text(raw):
    text = re.sub(r"[()_]", " ", raw)
    text = re.sub(r"\.+", " ", text)
    text = re.sub(rf"(?<=[A-Za-z])(?=[{_ARABIC}])|(?<=[{_ARABIC}])(?=[A-Za-z])", " ", text)
    text = re.sub(r"[A-Za-z]+", lambda m: m.group().lower(), text)
    return " ".join(HESITATIONS.get(w, w) for w in text.split())


def chars_per_second(text, duration):
    letters = sum(1 for c in text if c.isalpha())
    return letters / duration if duration > 0 else 0.0
