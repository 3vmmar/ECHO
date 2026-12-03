"""Text normalization rules for echo.scoring (internal to the package)."""

import re
import unicodedata

from echo.paths import SCORING_CONFIG_DIR
from echo.scoring.numbers import to_digits

DIACRITICS = re.compile("[ً-ٰٟۖ-ۭ]")
TATWEEL = "ـ"
ALEF_VARIANTS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا"})
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
APOSTROPHES = re.compile("['’‘`]")


def _read_list(name):
    lines = (SCORING_CONFIG_DIR / name).read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.startswith("#")]


def _punctuation_to_space(text):
    return "".join(" " if unicodedata.category(ch)[0] in "PS" else ch for ch in text)


def _base(text):
    """Character-level rules shared by every token."""
    text = unicodedata.normalize("NFKC", text)
    text = DIACRITICS.sub("", text).replace(TATWEEL, "")
    text = text.translate(ALEF_VARIANTS).translate(DIGITS)
    text = APOSTROPHES.sub("", text)
    text = _punctuation_to_space(text).lower()
    words = [re.sub("ى$", "ي", w) for w in text.split()]
    return words


def _fold_ta_marbuta(word):
    return re.sub("ة$", "ه", word)


HESITATIONS = {" ".join(_base(h)) for h in _read_list("hesitations.txt")}
# Alternative spellings are single words, keyed in their relaxed form.
ALT_SPELLINGS = {}
for _line in _read_list("alt_spellings.tsv")[1:]:
    _variant, _canonical = _line.split("\t")
    ALT_SPELLINGS[_fold_ta_marbuta(" ".join(_base(_variant)))] = _fold_ta_marbuta(" ".join(_base(_canonical)))


def strict(text):
    words = [w for w in _base(text) if w not in HESITATIONS]
    return " ".join(to_digits(words))


def relaxed(text):
    words = [_fold_ta_marbuta(w) for w in strict(text).split()]
    return " ".join(ALT_SPELLINGS.get(w, w) for w in words)
