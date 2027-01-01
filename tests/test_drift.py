import pytest
from conftest import NOW, _sample

from chaos import inject, prepare
from drift.report import compute_drift, split_reference


@pytest.fixture
def clean(spec):
    # Sur moins de quelques milliers de lignes, le hasard seul franchit le seuil de 0,1
    return prepare(_sample(spec.name, n=10_000), spec, NOW)


def test_no_drift_between_halves(clean, spec, tmp_path):
    reference, current = split_reference(clean)
    assert compute_drift(reference, current, spec, tmp_path).drifted == []


def test_drift_scenarios_are_detected(clean, spec, tmp_path):
    reference, current = split_reference(clean)
    for scenario in ("mean_drift", "category_drift"):
        bad, anomaly = inject(current, spec, scenario)
        result = compute_drift(reference, bad, spec, tmp_path)
        assert anomaly.column in result.drifted, (scenario, result.scores)
