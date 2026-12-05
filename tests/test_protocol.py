"""Consistency of configs/protocol.json and the LoRA/QLoRA configs."""

import json

import pytest

from echo import paths
from echo.asr import addendum, all_systems, protocol
from echo.lora import load_config


def test_fixed_decoding():
    p = protocol()
    assert (p["language"], p["task"], p["num_beams"], p["do_sample"], p["return_timestamps"],
            p["prompt"], p["condition_on_previous_text"]) == ("ar", "transcribe", 5, False, False,
                                                              None, False)


def test_comparisons_name_known_systems():
    p = protocol()
    assert set(p["required_systems"]) == {"A", "B", "C"}
    assert p["success_pairs"][0] == ["A", "C"]
    for a, b in p["comparisons"] + p["success_pairs"]:
        assert a in p["systems"] and b in p["systems"]


def test_every_config_fits_an_adapted_system():
    adapted = {(s["model"], s.get("quantization")) for s in all_systems().values() if s["lora"]}
    configs = sorted(paths.LORA_CONFIG_DIR.glob("*.json"))
    assert configs
    for f in configs:
        c = load_config(f)
        assert (c["base_model"], c["quantization"]) in adapted, f.name


def test_load_config_rejects_unknown_values(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"quantization": "8bit"}))
    with pytest.raises(ValueError):
        load_config(bad)
    bad.write_text(json.dumps({"extra_sources": ["web"]}))
    with pytest.raises(ValueError):
        load_config(bad)


def test_addendum_comparisons_name_known_systems():
    add = addendum()
    known = set(all_systems()) | {"B2"}
    for a, b in add["comparisons"] + add["success_pairs"]:
        assert a in known and b in known, (a, b)
