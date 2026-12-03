"""Checks on the reading scripts in docs/reading_scripts/.

The script text becomes the reference transcript of every clip, so it must
follow docs/transcription_guide.md: English words in Latin script, only the
listed loanwords in Arabic script, no hesitation spellings, numbers in words.
Lines must be short enough to stay inside the 5 to 20 second clip limits.
"""

import re
from pathlib import Path

import pytest

SCRIPTS = sorted((Path(__file__).resolve().parents[1] / "docs" / "reading_scripts").glob("SC*.tsv"))
STYLES = {"neutral", "happy", "sad", "angry"}
MIN_WORDS, MAX_WORDS = 10, 30
MIN_LINES = 50
# Recent English loans that the guide wants in Latin script (or reworded),
# and misspellings of words on the loanword list.
FORBIDDEN = ["سندوتش", "شيكولات", "كريمة", "برافو", "النوتة", "ايميل", "إيميل", "كرتون ", "كارتون", "كومباوند", "كلاكس",
             "أوتوبيس", "اوتوبيس", "النت ", "جروب", "كويز", "لابتوب", "واتس", "فيسبوك", "انستج",
             "بروجكت", "ميتنج", "اونلاين", "أونلاين", "كورس", "شيفت", "اوبر", "أوبر", "ديليفري",
             "دليفري", "بيتزا", "برجر", "بانيه", "تيشيرت", "جينز", "فيزا", "ماتش", "كابتن", "سوبر ماركت",
             "السنتر", "مستر ", "كارديو", "الهارد", " هارد", "الكود", "راوتر", "بلوك", "بوست", "شيف ", "فريزر", "سوتيه", "جول ", "جولين", "أيس ", "ايس ", "جرسون", "كيكة", "موبيل", "انترنت", "كمبيوتير", "فديو", "تاكسى", "ميكروباس"]
HESITATIONS = {"اا", "امم", "ام", "ااا", "اممم"}


def lines_of(path):
    rows = [r for r in path.read_text(encoding="utf-8").splitlines() if r and not r.startswith("#")]
    assert rows[0] == "style\ttext", path.name
    return [tuple(r.split("\t")) for r in rows[1:]]


def test_there_are_scripts():
    assert SCRIPTS


@pytest.mark.parametrize("path", SCRIPTS, ids=lambda p: p.stem)
def test_script_follows_guide(path):
    lines = lines_of(path)
    assert len(lines) >= MIN_LINES
    assert {s for s, _ in lines} == STYLES
    for i, (style, text) in enumerate(lines, start=1):
        where = f"{path.stem} line {i}"
        assert style in STYLES, where
        assert MIN_WORDS <= len(text.split()) <= MAX_WORDS, f"{where}: {len(text.split())} words"
        assert not re.search(r"[0-9٠-٩]", text), f"{where}: digits"
        assert not HESITATIONS & set(re.sub(r"[^\w\s]", " ", text).split()), f"{where}: hesitation"
        for bad in FORBIDDEN:
            assert bad not in text + " ", f"{where}: {bad.strip()}"
        assert text == text.strip() and "\t" not in text, where
