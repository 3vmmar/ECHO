import json

from echo import corpus, paths
from echo.public import chars_per_second, mgb3_text


def test_separators_and_brackets_removed():
    assert mgb3_text("معانا مين ... عصام ... ... تمام.") == "معانا مين عصام تمام"


def test_english_split_from_arabic_and_lowercased():
    assert mgb3_text("بال (Nuclear Physicsأو الهندسة") == "بال nuclear physics أو الهندسة"


def test_hesitations_mapped_and_am_left_alone():
    assert mgb3_text("آ قرص آم ام آه") == "اا قرص امم ام آه"


def test_public_source_is_a_default_source():
    assert corpus.source("M25") == "public"
    assert "public" in corpus.DEFAULT_SOURCES and "public" not in corpus.EXTRA_SOURCES


def test_chars_per_second():
    assert chars_per_second("ab cd", 2.0) == 2.0
    assert chars_per_second("ab", 0) == 0.0


def test_programme_split_is_disjoint_and_covers_every_genre():
    data = json.loads((paths.CONFIG_DIR / "split_public.json").read_text(encoding="utf-8"))
    parts = [set(data[p]) for p in ("train", "val", "test")]
    assert not (parts[0] & parts[1] or parts[0] & parts[2] or parts[1] & parts[2])
    assert set().union(*parts) == set(data["programmes"])
    genre = {k: v.rsplit("_", 1)[0] for k, v in data["programmes"].items()}
    for p in parts:
        assert {genre[x] for x in p} == set(genre.values())


def test_split_merges_both_files_without_conflicts():
    merged = corpus.split()
    natural = json.loads((paths.CONFIG_DIR / "split.json").read_text(encoding="utf-8"))
    assert merged["S01"] == "test" and merged["S02"] == "train"
    assert sum(len(natural[p]) for p in ("train", "val", "test")) + 45 == len(merged)
