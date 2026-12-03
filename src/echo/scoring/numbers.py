"""Deterministic number normalizer for echo.scoring (internal to the package).

Converts recognized Egyptian Arabic cardinal-number expressions to digits.
Digit glyphs are made ASCII earlier, in normalize. Unsupported or ambiguous
forms are left unchanged. The grammar and its tests are frozen on development
data.

Grammar
- A number word is a unit, teen, ten, hundred or thousand form (tables below).
- Parts are joined by "و", written alone or attached to the next number word.
  Units come before tens ("واحد و عشرين" = 21) and larger parts before
  smaller ones ("ميه و خمسه و عشرين" = 125).
- A thousands word directly after a number below 1000 multiplies it
  ("عشر تلاف" = 10000, "واحد و عشرين الف" = 21000).
- A single ambiguous word stays as it is: "ست" (lady), "تلات" and "اربع"
  (Tuesday, Wednesday), "واحده" (someone), "خمس" (a fifth) and so on.
"""

import re

# Keys use the scorer's normalized spelling (Alef folded) with final Ta Marbuta
# written as Ha, so "تلاتة" and "تلاته" match the same entry.
UNAMBIGUOUS = {
    "تلاته": 3, "ثلاثه": 3, "اربعه": 4, "خمسه": 5, "سته": 6, "سبعه": 7,
    "تمانيه": 8, "ثمانيه": 8, "تسعه": 9, "عشره": 10,
    "حداشر": 11, "احداشر": 11, "اتناشر": 12, "اطناشر": 12,
    "تلتاشر": 13, "تلاتاشر": 13, "اربعتاشر": 14, "اربعطاشر": 14,
    "خمستاشر": 15, "خمسطاشر": 15, "ستاشر": 16, "سطاشر": 16,
    "سبعتاشر": 17, "سبعطاشر": 17, "تمنتاشر": 18, "تمانتاشر": 18, "تمنطاشر": 18,
    "تسعتاشر": 19, "تسعطاشر": 19,
    "عشرين": 20, "تلاتين": 30, "ثلاثين": 30, "اربعين": 40, "خمسين": 50,
    "ستين": 60, "سبعين": 70, "تمانين": 80, "ثمانين": 80, "تسعين": 90,
    "ميه": 100, "مايه": 100, "مائه": 100, "ميتين": 200,
    "تلتميه": 300, "تلاتميه": 300, "ربعميه": 400, "خمسميه": 500,
    "ستميه": 600, "سبعميه": 700, "تمنميه": 800, "تسعميه": 900,
    "الف": 1000, "الفين": 2000,
}
AMBIGUOUS = {
    "واحد": 1, "واحده": 1, "اتنين": 2, "اثنين": 2, "تلات": 3, "ثلاث": 3,
    "اربع": 4, "خمس": 5, "ست": 6, "سبع": 7, "تمن": 8, "ثمان": 8, "تسع": 9,
    "عشر": 10,
}
THOUSANDS = {"تلاف", "الاف", "الف"}


def _key(word):
    return re.sub("ة$", "ه", word)


def _value(word):
    k = _key(word)
    if k in UNAMBIGUOUS:
        return UNAMBIGUOUS[k], False
    if k in AMBIGUOUS:
        return AMBIGUOUS[k], True
    return None, False


def _follows(p, q):
    """Whether part q may be added after part p."""
    if 1 <= p <= 9:
        return q in (20, 30, 40, 50, 60, 70, 80, 90)
    if p >= 100:
        return q < 10 ** (len(str(p)) - 1)
    return False


def _parse(words, i):
    """(value, next index, number of parts) for the expression at i, or None."""
    first, ambiguous = _value(words[i])
    if first is None:
        return None
    total, last, parts, j = first, first, 1, i + 1
    while j < len(words):
        if _key(words[j]) in THOUSANDS and total < 1000:
            total, last, parts, j = total * 1000, 1000, parts + 1, j + 1
            continue
        if words[j] == "و" and j + 1 < len(words):
            nxt, step = words[j + 1], 2
        elif words[j].startswith("و") and len(words[j]) > 1:
            nxt, step = words[j][1:], 1
        else:
            break
        q, _ = _value(nxt)
        if q is None or not _follows(last, q):
            break
        total, last, parts, j = total + q, q, parts + 1, j + step
    if parts == 1 and ambiguous:
        return None
    return total, j, parts


def to_digits(words):
    out, i = [], 0
    while i < len(words):
        parsed = _parse(words, i)
        if parsed is None:
            out.append(words[i])
            i += 1
        else:
            out.append(str(parsed[0]))
            i = parsed[1]
    return out
