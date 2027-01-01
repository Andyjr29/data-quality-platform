import pytest
from conftest import NOW, _sample
from prefect.testing.utilities import prefect_test_harness

from chaos import prepare
from orchestration import flows
from orchestration.alerts import send_alert


@pytest.fixture(scope="module")
def prefect_server():
    with prefect_test_harness():
        yield


@pytest.fixture
def sent(monkeypatch, tmp_path, spec, prefect_server):
    clean = prepare(_sample(spec.name, n=10_000), spec, NOW)
    messages = []
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(flows, "load_task", lambda spec, now: clean.assign(ingested_at=now))
    monkeypatch.setattr(flows, "send_alert", messages.append)
    return messages


def test_critical_failure_blocks_and_alerts(spec, sent):
    with pytest.raises(flows.QualityGateError):
        flows.quality_flow(spec.name, "null_spike")
    assert sent[0].startswith("[CRITIQUE]")
    assert flows.HISTORY.exists()


def test_clean_delivery_is_silent(spec, sent):
    assert flows.quality_flow(spec.name)["passed"]
    assert sent == []


def test_alert_without_webhook_is_not_sent(monkeypatch):
    monkeypatch.delenv("ALERT_WEBHOOK_URL", raising=False)
    assert send_alert("test") is False
