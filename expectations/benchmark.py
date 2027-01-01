"""Taux de détection : le bon type de contrôle doit échouer sur la bonne colonne."""

import pandas as pd

from chaos import SCENARIOS, DatasetSpec, inject
from expectations.gate import validate

# Une modalité inconnue est une dérive que le contrat rejette comme violation métier
ALSO_ACCEPTED = {"category_drift": {"business_rule"}}


def detection_table(
    clean: pd.DataFrame, spec: DatasetSpec, now: pd.Timestamp, seeds: range = range(10)
) -> pd.DataFrame:
    rows = []
    for scenario in SCENARIOS:
        for seed in seeds:
            bad, anomaly = inject(clean, spec, scenario, seed)
            accepted = {anomaly.check_type} | ALSO_ACCEPTED.get(scenario, set())
            detected = any(
                f.check_type in accepted and (anomaly.column is None or f.column == anomaly.column)
                for f in validate(bad, spec.name, now).failures
            )
            rows.append(
                {"dataset": spec.name, "scenario": scenario, "seed": seed, "detected": detected}
            )
    return pd.DataFrame(rows)
