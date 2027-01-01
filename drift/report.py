"""Rapport Evidently : colonnes dérivées et export HTML."""

from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd
from evidently import DataDefinition, Dataset, Report
from evidently.presets import DataDriftPreset

from chaos import DatasetSpec
from drift.model import TARGETS, feature_columns, train

THRESHOLD = 0.1


@dataclass(frozen=True)
class DriftResult:
    dataset: str
    scores: dict[str, float]
    html_path: str

    @property
    def drifted(self) -> list[str]:
        return sorted(c for c, score in self.scores.items() if score >= THRESHOLD)

    def to_dict(self) -> dict:
        return asdict(self) | {"drifted": self.drifted}


def split_reference(df: pd.DataFrame, seed: int = 42) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Deux moitiés disjointes : référence (entraînement) et lot courant (serving)."""
    reference = df.sample(frac=0.5, random_state=seed)
    return reference, df.drop(reference.index)


def compute_drift(
    reference: pd.DataFrame,
    current: pd.DataFrame,
    spec: DatasetSpec,
    out_dir: str = "reports/drift",
    max_rows: int = 50_000,
) -> DriftResult:
    model = train(reference, spec)
    features = feature_columns(reference, spec)
    target = TARGETS[spec.name][0]

    def scored(df: pd.DataFrame) -> pd.DataFrame:
        df = df.sample(min(len(df), max_rows), random_state=42)
        return df[[*features, target]].assign(prediction=model.predict_proba(df[features])[:, 1])

    ref, cur = scored(reference), scored(current)
    categorical = [
        c
        for c in ref.columns
        if c in {target, "SeniorCitizen"} or not pd.api.types.is_numeric_dtype(ref[c])
    ]
    definition = DataDefinition(
        categorical_columns=categorical,
        numerical_columns=[c for c in ref.columns if c not in categorical],
    )
    preset = DataDriftPreset(
        num_method="wasserstein",
        cat_method="jensenshannon",
        num_threshold=THRESHOLD,
        cat_threshold=THRESHOLD,
    )
    snapshot = Report([preset]).run(
        Dataset.from_pandas(cur, data_definition=definition),
        Dataset.from_pandas(ref, data_definition=definition),
    )
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    html = out / f"{spec.name}.html"
    snapshot.save_html(str(html))
    scores = {
        m["config"]["column"]: float(m["value"])
        for m in snapshot.dict()["metrics"]
        if "column" in m["config"]
    }
    return DriftResult(spec.name, scores, str(html))
