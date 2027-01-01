"""Données miniatures au schéma des sources (tests sans Kaggle) et preuves d'injection."""

import numpy as np
import pandas as pd
import pytest

from chaos import SPECS, prepare
from expectations.contracts import TELCO_CATEGORIES

NOW = pd.Timestamp("2027-01-01")


def _sample(name: str, n: int = 2_000) -> pd.DataFrame:
    rng = np.random.default_rng(0)
    if name == "telco":
        tenure = rng.integers(0, 72, n)
        monthly = rng.uniform(18, 119, n).round(2)
        total = np.where(tenure == 0, " ", (tenure * monthly).round(2).astype(str))
        data = {col: rng.choice(values, n) for col, values in TELCO_CATEGORIES.items()}
        data["Churn"] = rng.choice(["Yes", "No"], n, p=[0.27, 0.73])
        return pd.DataFrame(
            data
            | {
                "customerID": [f"C{i:05d}" for i in range(n)],
                "SeniorCitizen": rng.integers(0, 2, n),
                "tenure": tenure,
                "MonthlyCharges": monthly,
                "TotalCharges": total,
            }
        )
    data = {f"V{i}": rng.normal(size=n) for i in range(1, 29)}
    return pd.DataFrame(
        data
        | {
            "Time": np.arange(n, dtype=float),
            "Amount": rng.lognormal(4, 1, n).round(2),
            "Class": (np.arange(n) % 500 == 0).astype(int),
        }
    )


@pytest.fixture(params=list(SPECS))
def spec(request):
    return SPECS[request.param]


@pytest.fixture
def clean(spec):
    return prepare(_sample(spec.name), spec, NOW)
