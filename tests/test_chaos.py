import pandas as pd
import pytest
from evidence import EVIDENCE

from chaos import SCENARIOS, inject


def test_every_scenario_has_evidence():
    assert EVIDENCE.keys() == SCENARIOS.keys()


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_anomaly_is_injected(clean, spec, scenario):
    original = clean.copy()
    bad, anomaly = inject(clean, spec, scenario)
    assert EVIDENCE[scenario](clean, bad, spec)
    assert not EVIDENCE[scenario](clean, clean, spec)
    assert anomaly.affected_rows > 0
    pd.testing.assert_frame_equal(clean, original)


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_same_seed_same_result(clean, spec, scenario):
    first, _ = inject(clean, spec, scenario, seed=7)
    second, _ = inject(clean, spec, scenario, seed=7)
    pd.testing.assert_frame_equal(first, second)
