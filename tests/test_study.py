"""The usability study page: consent first, then corrections, then the diary-task ticks and notes."""

import csv
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def study(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("echo_app", ROOT / "app" / "app.py")
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    app.app.config.update(TESTING=True, SECRET_KEY="test-only")
    plan = {"partition": "val", "seed": 42, "participants": {
        "U1": [{"clip_id": "c1", "system": "A"}, {"clip_id": "c2", "system": "C"}],
        "U2": [{"clip_id": "c1", "system": "C"}, {"clip_id": "c2", "system": "A"}],
        "U3": [{"clip_id": "c3", "system": "A"}, {"clip_id": "c4", "system": "C"}]}}
    (tmp_path / "study").mkdir()
    (tmp_path / "study" / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    clips = {"c1": {"duration": 6.0, "wav_path": "c1.wav"}, "c2": {"duration": 12.0, "wav_path": "c2.wav"}}
    preds = {"A": {"c1": "a one", "c2": "a two"}, "C": {"c1": "c one", "c2": "c two"}}
    monkeypatch.setattr(app, "STUDY_DIR", tmp_path / "study")
    monkeypatch.setattr(app.study, "ITEMS_PER_PERSON", 2)
    monkeypatch.setattr(app, "STUDY_KEY", tmp_path / "consent" / "study_key.csv")
    monkeypatch.setattr(app, "_plan", lambda: (plan, clips, preds))
    return app.app.test_client(), tmp_path


def correct(client, code, index, seconds=30.0, replays=1):
    return client.post(f"/api/study/{code}/{index}", json={"final_text": "fixed", "seconds": seconds, "replays": replays})


def test_nothing_is_served_or_saved_before_consent(study):
    client, tmp = study
    assert client.get("/api/study/U1/0").status_code == 403
    assert client.get("/api/study/U1/0/audio").status_code == 403
    assert correct(client, "U1", 0).status_code == 403
    assert client.post("/api/study/U1/tasks", json={"edit": True}).status_code == 403
    assert client.post("/api/study/consent", json={"code": "U1", "agree": True}).status_code == 400
    assert client.post("/api/study/consent", json={"code": "U1", "name": "A"}).status_code == 400
    assert client.post("/api/study/consent", json={"code": "U9", "name": "A", "agree": True}).status_code == 404
    assert not (tmp / "study" / "log.jsonl").exists() and not (tmp / "consent").exists()


def test_a_full_session_keeps_the_name_apart_from_the_results(study):
    client, tmp = study
    assert client.post("/api/study/consent", json={"code": "U1", "name": " Sara  Ali ", "agree": True, "lang": "ar"}).status_code == 200
    assert client.post("/api/study/consent", json={"code": "U1", "name": "Again", "agree": True}).status_code == 200
    rows = list(csv.DictReader(open(tmp / "consent" / "study_key.csv", encoding="utf-8")))
    assert [(r["participant"], r["name"], r["consent_version"]) for r in rows] == [("U1", "Sara Ali", "study-v1")]

    item = client.get("/api/study/U1/0").get_json()
    assert item == {"index": 0, "total": 2, "text": "a one", "duration": 6.0, "audio": "/api/study/U1/0/audio"}
    assert "system" not in item
    assert correct(client, "U1", 0, seconds=30, replays=2).status_code == 200
    assert correct(client, "U1", 1, seconds=60, replays=0).status_code == 200
    assert client.get("/api/study/U1/2").status_code == 404

    saved = client.post("/api/study/U1/tasks", json={"edit": True, "save": True, "replay": False, "delete": True,
                                                     "notes": " Looked for the save button. "}).get_json()
    assert saved == {"edit": True, "save": True, "replay": False, "delete": True}
    client.post("/api/study/U1/tasks", json=saved)
    assert json.loads((tmp / "study" / "tasks.json").read_text())["U1"]["notes"] == "Looked for the save button."

    results = (tmp / "study" / "log.jsonl").read_text(encoding="utf-8") + (tmp / "study" / "tasks.json").read_text(encoding="utf-8")
    assert "Sara" not in results

    o = client.get("/api/study").get_json()
    u1 = next(p for p in o["participants"] if p["code"] == "U1")
    assert (u1["consented"], u1["corrected"], u1["total"], u1["tasks"]["delete"]) == (True, 2, 2, True)
    assert "notes" not in u1["tasks"] and o["summary"] == {}
    assert o["tasks_done"] == {"edit": 1, "save": 1, "replay": 0, "delete": 1} and o["tasks_recorded"] == 1


def test_a_corrected_clip_sent_twice_counts_once(study):
    client, _ = study
    client.post("/api/study/consent", json={"code": "U2", "name": "B", "agree": True})
    correct(client, "U2", 0, seconds=10)
    correct(client, "U2", 0, seconds=20)
    o = client.get("/api/study").get_json()
    assert next(p for p in o["participants"] if p["code"] == "U2")["corrected"] == 1
    assert o["summary"] == {}


def test_diary_actions_are_counted_from_a_moment_on(study):
    client, tmp = study
    client.post("/api/study/consent", json={"code": "U1", "name": "Test", "agree": True})
    assert client.get("/api/study/events?since=150&code=U1").status_code == 403
    assert client.post("/api/study/U1/observe").status_code == 200
    lines = [{"time": 100.0, "participant": "U1", "event": "saved"}, {"time": 200.0, "participant": "U1", "event": "saved"},
             {"time": 210.0, "participant": "U1", "event": "deleted"}, {"time": 210.0, "event": "deleted"},
             {"time": 210.0, "participant": "U2", "event": "saved"}]
    (tmp / "study" / "app_events.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
    assert client.get("/api/study/events?since=150&code=U1").get_json() == {"saved": 1, "deleted": 1}
    assert client.delete("/api/study/observe").status_code == 200
    assert client.get("/api/study/events?since=150&code=U1").status_code == 403


def test_the_study_ends_after_the_first_pair(study):
    client, _ = study
    assert [p["code"] for p in client.get("/api/study").get_json()["participants"]] == ["U1", "U2"]
    assert client.post("/api/study/consent", json={"code": "U3", "name": "C", "agree": True}).status_code == 404
    assert client.get("/api/study/U3/0").status_code == 403


def test_pair_export_uses_pooled_times_and_only_selected_codes(study):
    from echo import study as analysis

    client, tmp = study
    folder = tmp / "study"
    plan = analysis.read_plan(folder)
    (folder / "log.jsonl").write_text('{"participant":"U3"}\n')
    (folder / "tasks.json").write_text('{"U3":{"edit":true}}')
    for code in ("U1", "U2"):
        client.post("/api/study/consent", json={"code": code, "name": "Test", "agree": True})
        for i in (0, 1):
            correct(client, code, i, seconds=30)
        client.post(f"/api/study/{code}/tasks", json={"edit": True, "save": True, "replay": True, "delete": False,
                                                     "notes": "private"})
    o = client.get("/api/study").get_json()
    assert o["summary"]["A"]["sec_per_audio_min"] == 200.0
    assert o["tasks_done"]["edit"] == o["tasks_recorded"] == 2
    report = analysis.evaluate(plan, analysis.read_log(folder, plan), analysis.read_tasks(folder))
    assert report["systems"]["A"]["word_edits"] == 4
    assert report["systems"]["A"]["final_words"] == 2
    assert all(x not in json.dumps(report) for x in ("fixed", "a one", "private", "U1", "U3", "c1"))


def test_incomplete_or_invalid_data_never_becomes_a_paired_result(study):
    from echo import study as analysis

    client, tmp = study
    folder = tmp / "study"
    plan = analysis.read_plan(folder)
    assert analysis.evaluate(plan, [], {}) is None
    client.post("/api/study/consent", json={"code": "U1", "name": "Test", "agree": True})
    for seconds, replays in ((-1, 0), (0, 0), (10, -1), (10, 1.5)):
        assert correct(client, "U1", 0, seconds, replays).status_code == 400
    correct(client, "U1", 0)
    plan["participants"]["U1"][0]["clip_id"] = plan["participants"]["U2"][0]["clip_id"] = "wrong"
    with pytest.raises(ValueError):
        analysis.read_log(folder, plan)
    plan["partition"] = "test"
    with pytest.raises(ValueError):
        analysis.validate_plan(plan)


def test_wrong_plan_length_and_missing_task_are_not_complete(study):
    from echo import study as analysis

    _, tmp = study
    folder = tmp / "study"
    with pytest.raises(ValueError):
        analysis.read_plan(folder, expected_items=10)
    (folder / "tasks.json").write_text('{"U1":{"edit":true,"replay":true,"save":true}}')
    assert analysis.read_tasks(folder) == {}
