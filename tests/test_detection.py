from conftest import NOW

from chaos import inject
from expectations.benchmark import detection_table
from expectations.gate import validate


def test_clean_delivery_passes(clean, spec):
    assert validate(clean, spec.name, NOW).failures == []


def test_detection_rate_above_95_percent(clean, spec):
    table = detection_table(clean, spec, NOW)
    missed = table.loc[~table["detected"], ["scenario", "seed"]].to_dict("records")
    assert table["detected"].mean() > 0.95, missed


def test_critical_anomaly_blocks_gate(clean, spec):
    bad, _ = inject(clean, spec, "null_spike")
    assert not validate(bad, spec.name, NOW).passed


def test_drift_only_warns(clean, spec):
    drifted = clean.copy()
    upper = 150 if spec.name == "telco" else 50_000
    drifted[spec.amount_column] = (drifted[spec.amount_column] * 1.4).clip(upper=upper)
    report = validate(drifted, spec.name, NOW)
    assert report.passed
    assert {f.check_type for f in report.failures} == {"drift"}
