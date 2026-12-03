"""Tests for echo.scoring through its interface: normalize() and score().

Covers the strict and relaxed rules, the number normalizer and WER/CER
counts. Uses synthetic strings only, never real transcripts.
"""

import math

import pytest

from echo.scoring import normalize, score


# Strict rules

def test_diacritics_and_tatweel_removed():
    assert normalize("كَتَبَ") == "كتب"
    assert normalize("جـــميل") == "جميل"


def test_alef_variants_and_final_alef_maqsura():
    assert normalize("أنا إمبارح آخر") == "انا امبارح اخر"
    assert normalize("على مستشفى") == "علي مستشفي"


def test_ta_marbuta_kept_distinct_from_ha():
    assert normalize("مدرسة") != normalize("مدرسه")


def test_punctuation_and_whitespace():
    assert normalize("  كدا،   يعني؟ ok!  ") == "كدا يعني ok"
    assert normalize("sugar-free") == "sugar free"
    assert normalize("don't") == "dont"


def test_english_lowercased_and_kept_latin():
    assert normalize("Black Coffee") == "black coffee"


def test_hesitations_dropped_but_not_mother():
    assert normalize("امم انا اا رحت") == "انا رحت"
    assert normalize("أم احمد") == "ام احمد"


def test_arabic_indic_digits():
    assert normalize("الساعة ٨") == "الساعة 8"


# Numbers

@pytest.mark.parametrize("spoken, digits", [
    ("واحد و عشرين سنه", "21 سنه"),
    ("خمسه وعشرين", "25"),
    ("الساعه تمانيه ونص", "الساعه 8 ونص"),
    ("عشر تلاف خطوه", "10000 خطوه"),
    ("ميه و خمسه و عشرين", "125"),
    ("الفين و ميه", "2100"),
    ("واحد و عشرين الف", "21000"),
    ("احداشر", "11"),
    ("تلاتة", "3"),
])
def test_number_expressions(spoken, digits):
    assert normalize(spoken) == digits


@pytest.mark.parametrize("text", [
    "بروح تلات واربع و خميس",  # Tuesday and Wednesday
    "واحده صاحبتي",            # someone
    "ست البيت",                # lady
    "سبت و حد و اربع",
])
def test_ambiguous_words_unchanged(text):
    assert normalize(text) == text


def test_number_on_both_sides_matches():
    assert score("عندي ٢١ سنه", "عندي واحد و عشرين سنه").wer == 0


# Relaxed rules

def test_relaxed_folds_final_ta_marbuta_only():
    assert normalize("مدرسة", relaxed=True) == normalize("مدرسه", relaxed=True)
    assert normalize("ةكتب", relaxed=True) == "ةكتب"


def test_relaxed_never_lowers_strict_errors():
    s = score("المدرسة كبيرة", "المدرسه كبيره")
    r = score("المدرسة كبيرة", "المدرسه كبيره", relaxed=True)
    assert s.wer == 1 and r.wer == 0


# Counts

def test_counts_for_known_edits():
    s = score("انا رحت الكليه النهارده", "انا روحت الكليه النهارده بدري")
    assert (s.word_sub, s.word_del, s.word_ins, s.words) == (1, 0, 1, 4)
    assert s.wer == 0.5


def test_cer_ignores_spaces():
    s = score("ab cd", "abcd")
    assert s.cer == 0 and s.wer == 1.0


def test_deletion_and_empty_hypothesis():
    s = score("انا رحت", "")
    assert (s.word_del, s.wer) == (2, 1.0)


def test_pooling_adds_counts_not_rates():
    pooled = score(["a b c d", "e"], ["a b c d", "x"])
    assert pooled.wer == pytest.approx(1 / 5)
    assert (score("a b c d", "a b c d") + score("e", "x")).wer == pooled.wer


def test_empty_reference_gives_nan():
    assert math.isnan(score("امم", "").wer)


def test_mismatched_lengths_raise():
    with pytest.raises(ValueError):
        score(["a"], ["a", "b"])
