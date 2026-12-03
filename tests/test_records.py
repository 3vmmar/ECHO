"""Tests for echo.records: write-once outputs refuse to overwrite and runs are appended."""

import json

import pytest

from echo import paths, records


def test_write_once_refuses_to_overwrite(tmp_path):
    target = tmp_path / "sub" / "pred.json"
    records.write_once(target, {"a": "مرحبا"})
    assert json.loads(target.read_text(encoding="utf-8")) == {"a": "مرحبا"}
    with pytest.raises(FileExistsError):
        records.write_once(target, {"a": "changed"})
    assert json.loads(target.read_text(encoding="utf-8")) == {"a": "مرحبا"}


def test_write_once_text(tmp_path):
    records.write_once(tmp_path / "x.txt", "hello")
    assert (tmp_path / "x.txt").read_text(encoding="utf-8") == "hello"


def test_log_run_appends(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "RUNS_DIR", tmp_path)
    records.log_run({"run": 1, "status": "ok"})
    records.log_run({"run": 2, "status": "failed"})
    lines = [json.loads(x) for x in (tmp_path / "runs.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [x["run"] for x in lines] == [1, 2] and all("time" in x for x in lines)
