import json

import pytest

from echo import addendum, diagnostics, paths, pipeline


def _run(tmp, name, model, quant, wer):
    (tmp / f"{name}.json").write_text(json.dumps({
        "kind": "lora", "name": name, "best_step": 100, "best_val_wer": wer, "full_val_wer": wer,
        "config": {"base_model": model, "quantization": quant}}), encoding="utf-8")


def test_selection_picks_lowest_validation_wer_per_system(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "RUNS_DIR", tmp_path)
    _run(tmp_path, "s_r16_attn", "openai/whisper-small", None, 0.40)
    _run(tmp_path, "s_r16_all", "openai/whisper-small", None, 0.35)
    _run(tmp_path, "s_q16_attn", "openai/whisper-small", "4bit", 0.30)
    _run(tmp_path, "m_r16_attn", "openai/whisper-medium", None, 0.25)
    _run(tmp_path, "undeclared", "openai/whisper-medium", None, 0.01)
    picks = pipeline.selection()
    assert picks["C"]["name"] == "s_r16_all"
    assert picks["C-Q"]["name"] == "s_q16_attn"
    assert picks["C-M"]["name"] == "m_r16_attn"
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
    for name, subset, full in (("s_r8_attn", 0.30, 0.50), ("s_r16_attn", 0.40, 0.45),
                               ("s_r16_all", 0.10, None)):
        (tmp_path / f"{name}.json").write_text(json.dumps({
            "kind": "lora", "name": name, "best_step": 1, "best_val_wer": subset, "full_val_wer": full,
            "config": {"base_model": "openai/whisper-small", "quantization": None}}), encoding="utf-8")
    assert pipeline.selection()["C"]["name"] == "s_r16_attn"


@pytest.mark.parametrize("stage", ["final", "addendum"])
def test_saved_reports_never_trigger_test_inference(stage, tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "TABLES_DIR", tmp_path)
    monkeypatch.setattr(paths, "PREDICTIONS_DIR", tmp_path)

    def unexpected_script(*args):
        pytest.fail(f"Attempted to run {args[0]} despite a saved evaluation")

    monkeypatch.setattr(pipeline, "run_script", unexpected_script)
    report = {"frozen": pipeline.frozen(), "predictions": {"A": {"file": "A_test.json"}}}
    if stage == "addendum":
        report["frozen_addendum"] = addendum.frozen()
    (tmp_path / f"{stage}_evaluation.json").write_text(json.dumps(report), encoding="utf-8")
    evaluate = pipeline.final_test if stage == "final" else pipeline.addendum_test
    assert evaluate() == report
    assert diagnostics.test_inputs(report) == ([], {})
    report["frozen"]["git_commit"] = "different"
    (tmp_path / f"{stage}_evaluation.json").write_text(json.dumps(report), encoding="utf-8")
    with pytest.raises(pipeline.StepFailed, match="freeze"):
        evaluate()


def test_archived_diagnostics_check_the_report_and_clip_ids(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "PREDICTIONS_DIR", tmp_path)
    clips = [{"clip_id": "one", "reference": "example"}]
    monkeypatch.setattr(diagnostics.corpus, "diary_clips", lambda partition: clips)
    report = {"frozen": {"protocol_sha256": "original"}, "tables": {"pooled": {"A": {"clips": 1}}},
              "predictions": {"A": {"file": "A_test.json", "revision": "first"}}}
    archived = {"meta": {"revision": "first", "protocol_hash": "original", "system": "A", "partition": "test"},
                "predictions": {"one": "example"}}
    file = tmp_path / "A_test.json"
    file.write_text(json.dumps(archived), encoding="utf-8")
    assert diagnostics.test_inputs(report) == (clips, {"A": {"one": "example"}})
    archived["predictions"] = {"two": "example"}
    file.write_text(json.dumps(archived), encoding="utf-8")
    with pytest.raises(ValueError, match="A_test.json"):
        diagnostics.test_inputs(report)


def test_english_misses_count_occurrences_within_each_clip():
    clips = [{"clip_id": "1", "reference": "Echo ECHO, تمام"},
             {"clip_id": "2", "reference": "echo test"}]
    assert diagnostics.english_counts(clips, {"1": "echo", "2": "Echo echo"}) == (4, 2)
    assert diagnostics.english_counts([{"clip_id": "1", "reference": "تمام"}], {"1": ""}) == (0, 0)


def test_excessive_length_threshold_is_strictly_greater_than_double():
    clips = [{"clip_id": "1", "reference": "a"}, {"clip_id": "2", "reference": "b"}]
    assert diagnostics.excessive_length(clips, {"1": "a b", "2": "b c d"}) == 1
