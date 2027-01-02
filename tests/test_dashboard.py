import json

from streamlit.testing.v1 import AppTest

from dashboard.score import load_history, quality_score

FAILURE = {"column": "amount", "rule": "not_nullable", "severity": "critical"}


def _entry(**changes) -> dict:
    base = {
        "timestamp": "2027-01-01T10:00:00",
        "dataset": "telco",
        "scenario": None,
        "rows": 10,
        "passed": True,
        "failures": [],
        "drifted": [],
    }
    return base | changes


def test_score():
    assert quality_score(_entry()) == 100
    assert quality_score(_entry(drifted=["a", "b"])) == 90
    assert quality_score(_entry(failures=[FAILURE])) == 50
    assert quality_score(_entry(failures=[FAILURE] * 3)) == 0


def test_history(tmp_path):
    path = tmp_path / "history.jsonl"
    assert load_history(path).empty
    blocked = _entry(passed=False, failures=[FAILURE])
    path.write_text(f"{json.dumps(_entry())}\n{json.dumps(blocked)}\n", encoding="utf-8")
    assert load_history(path)["statut"].tolist() == ["OK", "Bloqué"]


def test_app_starts_without_history(monkeypatch, tmp_path):
    from pathlib import Path

    app = Path("dashboard/app.py").resolve()
    monkeypatch.chdir(tmp_path)
    page = AppTest.from_file(str(app)).run(timeout=30)
    assert not page.exception
    assert page.info


def test_app_shows_snapshot(monkeypatch, tmp_path):
    from pathlib import Path

    app = Path("dashboard/app.py").resolve()
    (tmp_path / "dashboard").mkdir()
    snapshot = tmp_path / "dashboard" / "history.jsonl"
    snapshot.write_text(json.dumps(_entry()), encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    page = AppTest.from_file(str(app)).run(timeout=30)
    assert not page.exception
    assert page.metric[0].value == "100/100"
