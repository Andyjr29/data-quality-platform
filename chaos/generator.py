"""Injecteurs d'anomalies, reproductibles via une seed."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pandas as pd

from chaos.datasets import DatasetSpec


@dataclass(frozen=True)
class Anomaly:
    """Vérité terrain d'une anomalie injectée."""

    scenario: str
    check_type: str
    column: str | None
    affected_rows: int


Result = tuple[pd.DataFrame, Anomaly]
Injector = Callable[[pd.DataFrame, DatasetSpec, np.random.Generator], Result]


def _pick(df: pd.DataFrame, rng: np.random.Generator, ratio: float) -> np.ndarray:
    return rng.choice(len(df), size=max(1, int(len(df) * ratio)), replace=False)


def rename_column(df, spec, rng) -> Result:
    col = spec.amount_column
    out = df.rename(columns={col: f"{col}_v2"})
    return out, Anomaly("rename_column", "schema", col, len(df))


def null_spike(df, spec, rng) -> Result:
    out, rows = df.copy(), _pick(df, rng, 0.15)
    out.loc[out.index[rows], spec.null_column] = np.nan
    return out, Anomaly("null_spike", "completeness", spec.null_column, len(rows))


def duplicates(df, spec, rng) -> Result:
    rows = _pick(df, rng, 0.05)
    out = pd.concat([df, df.iloc[rows]], ignore_index=True)
    return out, Anomaly("duplicates", "uniqueness", spec.key, len(rows))


def business_range(df, spec, rng) -> Result:
    """Montants négatifs (erreur métier) ou démesurés."""
    out, rows = df.copy(), _pick(df, rng, 0.01)
    out.loc[out.index[rows], spec.amount_column] = rng.choice([-500.0, 1_000_000.0], len(rows))
    return out, Anomaly("business_range", "business_rule", spec.amount_column, len(rows))


def mean_drift(df, spec, rng) -> Result:
    out = df.copy()
    out[spec.amount_column] = out[spec.amount_column] * rng.uniform(1.6, 2.0)
    return out, Anomaly("mean_drift", "drift", spec.amount_column, len(df))


def category_drift(df, spec, rng) -> Result:
    out, rows = df.copy(), _pick(df, rng, spec.drift_ratio)
    out.loc[out.index[rows], spec.category_column] = spec.drift_value
    return out, Anomaly("category_drift", "drift", spec.category_column, len(rows))


def stale_data(df, spec, rng) -> Result:
    out = df.copy()
    out["ingested_at"] = out["ingested_at"] - pd.Timedelta(days=int(rng.integers(3, 10)))
    return out, Anomaly("stale_data", "freshness", "ingested_at", len(df))


SCENARIOS: dict[str, Injector] = {
    fn.__name__: fn
    for fn in (
        rename_column,
        null_spike,
        duplicates,
        business_range,
        mean_drift,
        category_drift,
        stale_data,
    )
}


def inject(df: pd.DataFrame, spec: DatasetSpec, scenario: str, seed: int = 42) -> Result:
    """Applique un scénario sans modifier le DataFrame d'entrée."""
    return SCENARIOS[scenario](df, spec, np.random.default_rng(seed))
