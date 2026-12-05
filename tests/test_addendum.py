import json

from echo import addendum, asr, paths, pipeline
from echo.lora import load_config

TURBO = "openai/whisper-large-v3-turbo"


def test_addendum_adds_systems_without_touching_the_frozen_protocol():
    frozen_systems = asr.protocol()["systems"]
    merged = asr.all_systems()
    assert {s: merged[s] for s in frozen_systems} == frozen_systems
    added = asr.addendum()["systems"]
    assert set(added) == set(merged) - set(frozen_systems)
    pinned = [s for s, spec in added.items() if spec.get("role") == "B2 candidate" or spec["model"] == TURBO]
    assert all(added[s].get("revision") for s in pinned), "B2 candidates and Turbo must pin a revision"
    assert set(asr.addendum()["b2_candidates"]) <= set(added)


def test_added_systems_are_locked_on_test_until_the_addendum_freeze(tmp_path, monkeypatch):
    monkeypatch.setattr(addendum, "FROZEN_FILE", tmp_path / "frozen_addendum.json")
    assert addendum.test_block_reason("C") is None
    assert "08b_freeze_addendum" in addendum.test_block_reason("A-T")
    assert addendum.test_block_reason("B2-cs") is not None
    assert addendum.test_block_reason("nonexistent") is not None
    addendum.FROZEN_FILE.write_text(json.dumps({"b2": {"system": "B2-cs"}, "selected": {}}), encoding="utf-8")
    assert addendum.test_block_reason("A-T") is None
    assert addendum.test_block_reason("B2-cs") is None
    assert "not selected" in addendum.test_block_reason("B2-egy1")


def test_b2_choice_is_the_lowest_validation_wer_and_deterministic():
    assert addendum.b2_choice({"B2-cs": 0.50, "B2-egy1": 0.42, "B2-egy4": 0.47}) == "B2-egy1"
    assert addendum.b2_choice({"B2-egy4": 0.40, "B2-cs": 0.40}) == "B2-cs"


def test_turbo_selection_matches_model_quantization_and_revision(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "RUNS_DIR", tmp_path)
    rev = asr.addendum()["systems"]["C-T"]["revision"]

    def run(name, quant, wer, revision):
        (tmp_path / f"{name}.json").write_text(json.dumps({
            "kind": "lora", "name": name, "best_step": 100, "best_val_wer": wer, "full_val_wer": wer,
            "config": {"base_model": TURBO, "quantization": quant, "revision": revision}}), encoding="utf-8")

    run("t_a", None, 0.30, rev)
    run("t_b", None, 0.20, "other-revision")
    run("t_q", "4bit", 0.32, rev)
    picks = pipeline.addendum_selection()["runs"]
    assert picks["C-T"]["name"] == "t_a"
    assert picks["C-TQ"]["name"] == "t_q"
    assert "C-T" not in pipeline.selection(), "Turbo runs never enter the frozen selection"


def test_turbo_configs_match_their_added_systems():
    spec = asr.addendum()["systems"]
    for name, system in (("t_r16_attn", "C-T"), ("t_q16_attn", "C-TQ"), ("t_r16_all", "C-T"), ("t_q16_all", "C-TQ")):
        cfg = load_config(paths.LORA_CONFIG_DIR / f"{name}.json")
        assert (cfg["base_model"], cfg["quantization"], cfg["revision"]) == (
            spec[system]["model"], spec[system]["quantization"], spec[system]["revision"])


def test_search_space_splits_cleanly_between_the_rounds():
    added = asr.addendum()["search_space"]
    names = {f.stem for f in paths.LORA_CONFIG_DIR.glob("*.json")}
    assert set(added) <= names
    assert len(names - set(added)) == 10, "round 1 (notebook 03) has exactly its 10 frozen configurations"
    adapted = {(s["model"], s.get("quantization")) for s in asr.addendum()["systems"].values() if s["lora"]}
    for n in added:
        cfg = load_config(paths.LORA_CONFIG_DIR / f"{n}.json")
        assert (cfg["base_model"], cfg["quantization"]) in adapted, n


def test_round_two_selects_across_both_rounds(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "RUNS_DIR", tmp_path)

    def run(name, model, quant, wer):
        (tmp_path / f"{name}.json").write_text(json.dumps({
            "kind": "lora", "name": name, "best_step": 100, "best_val_wer": wer, "full_val_wer": wer,
            "config": {"base_model": model, "quantization": quant, "revision": None}}), encoding="utf-8")

    run("m_r16_attn", "openai/whisper-medium", None, 0.36)
    run("m_r16_all", "openai/whisper-medium", None, 0.31)
    run("s_r16_all", "openai/whisper-small", None, 0.43)
    run("s_r32_all_read", "openai/whisper-small", None, 0.45)
    picks = pipeline.addendum_selection()["runs"]
    assert picks["C-M2"]["name"] == "m_r16_all"
    assert picks["C2"]["name"] == "s_r16_all", "a round-1 run can still be the best"
