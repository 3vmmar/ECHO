"""Tests for echo.evaluation: pooled tables, the paired speaker bootstrap and the success criteria.

Uses synthetic error counts with known answers.
"""

import pytest

from echo.evaluation import bootstrap, success, tables
from echo.scoring import Score


def row(speaker, errors, words, mixed=False, relaxed_errors=None):
    return {"speaker_id": speaker, "clip_id": f"{speaker}_{errors}_{words}", "mixed_language": mixed,
            "strict": Score(word_sub=errors, words=words, chars=words * 4),
            "relaxed": Score(word_sub=errors if relaxed_errors is None else relaxed_errors,
                             words=words, chars=words * 4)}


SPEAKERS = ["S01", "S04", "S08", "S09", "S20", "S21"]


def system(errors_per_speaker, relaxed=None):
    return [row(s, e, 100, mixed=(i == 0), relaxed_errors=None if relaxed is None else relaxed[i])
            for i, (s, e) in enumerate(zip(SPEAKERS, errors_per_speaker))]


def test_tables_pool_counts_not_rates():
    results = {"A": [row("S01", 10, 100), row("S01", 0, 10)]}
    t = tables(results)
    assert t["pooled"]["A"]["wer"] == pytest.approx(10 / 110)
    assert t["speakers"]["A"]["S01"]["words"] == 110


def test_tables_split_mixed_language():
    t = tables({"A": system([10, 20, 30, 40, 50, 60])})
    assert t["mixed_language"]["A"]["mixed"]["clips"] == 1
    assert t["mixed_language"]["A"]["arabic_only"]["clips"] == 5


def test_bootstrap_identical_systems_gives_zero():
    a = system([30, 40, 50, 60, 70, 80])
    b = bootstrap({"A": a, "C": a}, "A", "C")
    assert b["difference"] == 0 and b["ci_low"] == 0 and b["ci_high"] == 0


def test_bootstrap_uniform_improvement_is_inside_interval_and_deterministic():
    results = {"A": system([30, 40, 50, 60, 70, 80]), "C": system([20, 30, 40, 50, 60, 70])}
    b1 = bootstrap(results, "A", "C", resamples=500, seed=1)
    b2 = bootstrap(results, "A", "C", resamples=500, seed=1)
    assert b1 == b2
    assert b1["difference"] == pytest.approx(0.10)
    assert b1["ci_low"] == pytest.approx(0.10) and b1["ci_high"] == pytest.approx(0.10)


def test_bootstrap_requires_same_references():
    a, c = system([1, 1, 1, 1, 1, 1]), system([1, 1, 1, 1, 1, 1])
    c[0] = row("S01", 1, 50)
    with pytest.raises(ValueError):
        bootstrap({"A": a, "C": c}, "A", "C")


def test_success_all_met():
    results = {"A": system([50] * 6), "C": system([40, 40, 40, 40, 40, 60])}
    s = success(results)
    assert s["criteria"]["relative_reduction"]["value"] == pytest.approx(40 / 300)
    assert s["criteria"]["speakers_improved"]["value"] == 5
    assert s["all_met"]


def test_success_fails_on_speakers_and_relaxed():
    results = {"A": system([50] * 6, relaxed=[40] * 6),
               "C": system([20, 20, 20, 50, 50, 50], relaxed=[40] * 6)}
    c = success(results)["criteria"]
    assert c["relative_reduction"]["met"]
    assert not c["speakers_improved"]["met"]
    assert not c["relaxed_reduction"]["met"]


def test_success_target_scales_to_twelve_programmes():
    units = [f"M{i:02d}" for i in range(12)]
    a = [row(u, 50, 100) for u in units]
    c = [row(u, 40 if i < 10 else 60, 100) for i, u in enumerate(units)]
    s = success({"A": a, "C": c})["criteria"]["speakers_improved"]
    assert s["target"] == 10 and s["value"] == 10 and s["met"]
