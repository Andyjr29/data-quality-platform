"""Données miniatures au schéma des sources (tests sans Kaggle) et preuves d'injection."""

import numpy as np
import pandas as pd
import pytest

from chaos import SPECS, prepare

NOW = pd.Timestamp("2027-01-01")


def _sample(name: str, n: int = 1_000) -> pd.DataFrame:
    rng = np.random.default_rng(0)
    if name == "telco":
        tenure = rng.integers(0, 72, n)
        monthly = rng.uniform(18, 119, n).round(2)
        total = np.where(tenure == 0, " ", (tenure * monthly).round(2).astype(str))
        return pd.DataFrame(
            {
                "customerID": [f"C{i:05d}" for i in range(n)],
                "tenure": tenure,
                "Contract": rng.choice(["Month-to-month", "One year", "Two year"], n),
                "MonthlyCharges": monthly,
                "TotalCharges": total,
            }
        )
    return pd.DataFrame(
        {
            "Time": np.arange(n),
            "V1": rng.normal(size=n),
            "Amount": rng.lognormal(3, 1, n).round(2),
            "Class": (np.arange(n) % 500 == 0).astype(int),
        }
    )


@pytest.fixture(params=list(SPECS))
def spec(request):
    return SPECS[request.param]


@pytest.fixture
def clean(spec):
    return prepare(_sample(spec.name), spec, NOW)
