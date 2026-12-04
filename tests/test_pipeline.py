import json

from echo import paths, pipeline


def _run(tmp, name, model, quant, wer):
    (tmp / f"{name}.json").write_text(json.dumps({
        "kind": "lora", "name": name, "best_step": 100, "best_val_wer": wer,
        "config": {"base_model": model, "quantization": quant}}), encoding="utf-8")


def test_selection_picks_lowest_validation_wer_per_system(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "RUNS_DIR", tmp_path)
    _run(tmp_path, "s_a", "openai/whisper-small", None, 0.40)
    _run(tmp_path, "s_b", "openai/whisper-small", None, 0.35)
    _run(tmp_path, "s_q", "openai/whisper-small", "4bit", 0.30)
    _run(tmp_path, "m_r", "openai/whisper-medium", None, 0.25)
    picks = pipeline.selection()
    assert picks["C"]["name"] == "s_b"
    assert picks["C-Q"]["name"] == "s_q"
    assert picks["C-M"]["name"] == "m_r"
    assert "C-MQ" not in picks


def test_transcribe_skips_existing_predictions(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(paths, "PREDICTIONS_DIR", tmp_path)
    (tmp_path / "A_val.json").write_text("{}", encoding="utf-8")
    assert pipeline.transcribe("A", "val") == tmp_path / "A_val.json"
    assert "skipped" in capsys.readouterr().out


def test_early_stop_subset_is_fixed_and_covers_every_unit():
    from echo.lora import early_stop_subset
    clips = [{"speaker_id": f"M{u}", "clip_id": f"M{u}_{i:04d}"} for u in (12, 13, 25) for i in range(9)]
    a = early_stop_subset(clips, 1 / 3, 42)
    assert a == early_stop_subset(list(reversed(clips)), 1 / 3, 42)
    assert len(a) == 9 and {c["speaker_id"] for c in a} == {"M12", "M13", "M25"}


def test_selection_prefers_full_validation_wer(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "RUNS_DIR", tmp_path)
    for name, subset, full in (("s_x", 0.30, 0.50), ("s_y", 0.40, 0.45)):
        (tmp_path / f"{name}.json").write_text(json.dumps({
            "kind": "lora", "name": name, "best_step": 1, "best_val_wer": subset, "full_val_wer": full,
            "config": {"base_model": "openai/whisper-small", "quantization": None}}), encoding="utf-8")
    assert pipeline.selection()["C"]["name"] == "s_y"
