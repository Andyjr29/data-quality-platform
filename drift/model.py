"""Modèle de référence dont on surveille la sortie."""

import pandas as pd
from sklearn.compose import make_column_selector, make_column_transformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from chaos import DatasetSpec

TARGETS = {"telco": ("Churn", "Yes"), "creditcard": ("Class", 1)}


def feature_columns(df: pd.DataFrame, spec: DatasetSpec) -> list[str]:
    # L'identifiant, la date d'ingestion et le temps écoulé ne sont pas des variables du modèle
    excluded = {spec.key, "ingested_at", "Time", TARGETS[spec.name][0]}
    return [c for c in df.columns if c not in excluded]


def train(reference: pd.DataFrame, spec: DatasetSpec) -> Pipeline:
    column, positive = TARGETS[spec.name]
    encoder = make_column_transformer(
        (StandardScaler(), make_column_selector(dtype_include="number")),
        (OneHotEncoder(handle_unknown="ignore"), make_column_selector(dtype_exclude="number")),
    )
    model = make_pipeline(encoder, LogisticRegression(max_iter=1_000))
    return model.fit(reference[feature_columns(reference, spec)], reference[column] == positive)
