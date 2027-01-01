"""Téléchargement et préparation des datasets Kaggle."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class DatasetSpec:
    name: str
    slug: str
    filename: str
    key: str | None  # None : l'unicité porte sur la ligne entière
    null_column: str
    amount_column: str
    category_column: str
    drift_value: object
    drift_ratio: float


TELCO = DatasetSpec(
    name="telco",
    slug="blastchar/telco-customer-churn",
    filename="WA_Fn-UseC_-Telco-Customer-Churn.csv",
    key="customerID",
    null_column="TotalCharges",
    amount_column="MonthlyCharges",
    category_column="Contract",
    drift_value="Weekly",  # modalité inconnue
    drift_ratio=0.4,
)

CREDITCARD = DatasetSpec(
    name="creditcard",
    slug="mlg-ulb/creditcardfraud",
    filename="creditcard.csv",
    key=None,
    null_column="V1",
    amount_column="Amount",
    category_column="Class",
    drift_value=1,  # pic de fraude
    drift_ratio=0.05,
)

SPECS = {spec.name: spec for spec in (TELCO, CREDITCARD)}


def prepare(raw: pd.DataFrame, spec: DatasetSpec, now: pd.Timestamp) -> pd.DataFrame:
    """Construit la référence propre et ajoute la date d'ingestion (absente des sources)."""
    df = raw.copy()
    if spec.name == "telco":
        # TotalCharges est du texte, vide pour les clients sans ancienneté
        total = pd.to_numeric(df["TotalCharges"], errors="coerce")
        df["TotalCharges"] = total.mask(total.isna() & df["tenure"].eq(0), 0.0)
    if spec.key is None:
        df = df.drop_duplicates(ignore_index=True)
    df["ingested_at"] = now
    return df


def load(spec: DatasetSpec, raw_dir: str = "data/raw", now: pd.Timestamp | None = None):
    now = pd.Timestamp.now() if now is None else now
    return prepare(pd.read_csv(Path(raw_dir) / spec.filename), spec, now)
