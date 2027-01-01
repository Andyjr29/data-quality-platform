"""Preuve observable de chaque anomalie."""

import pandas as pd


def _dups(df, spec) -> int:
    subset = [spec.key] if spec.key else [c for c in df.columns if c != "ingested_at"]
    return int(df.duplicated(subset=subset).sum())


def _share(df, spec) -> float:
    return (df[spec.category_column] == spec.drift_value).mean()


EVIDENCE = {
    "rename_column": lambda ref, bad, s: s.amount_column not in bad.columns,
    "null_spike": lambda ref, bad, s: bad[s.null_column].isna().mean() > 0.10,
    "duplicates": lambda ref, bad, s: _dups(bad, s) > 0,
    "business_range": lambda ref, bad, s: (~bad[s.amount_column].between(0, 100_000)).any(),
    "mean_drift": lambda ref, bad, s: (
        bad[s.amount_column].mean() > 1.5 * ref[s.amount_column].mean()
    ),
    "category_drift": lambda ref, bad, s: _share(bad, s) > _share(ref, s) + s.drift_ratio / 2,
    "stale_data": lambda ref, bad, s: (
        ref["ingested_at"].max() - bad["ingested_at"].max() > pd.Timedelta(days=1)
    ),
}
