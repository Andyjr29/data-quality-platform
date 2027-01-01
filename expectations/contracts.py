"""Contrats Pandera versionnés. Chaque règle est nommée `type:description`."""

import pandas as pd
import pandera.pandas as pa

CONTRACT_VERSION = "1.0.0"

YES_NO = ["Yes", "No"]
INTERNET_OPTION = ["Yes", "No", "No internet service"]

TELCO_CATEGORIES = {
    "gender": ["Female", "Male"],
    "Partner": YES_NO,
    "Dependents": YES_NO,
    "PhoneService": YES_NO,
    "MultipleLines": ["Yes", "No", "No phone service"],
    "InternetService": ["DSL", "Fiber optic", "No"],
    "OnlineSecurity": INTERNET_OPTION,
    "OnlineBackup": INTERNET_OPTION,
    "DeviceProtection": INTERNET_OPTION,
    "TechSupport": INTERNET_OPTION,
    "StreamingTV": INTERNET_OPTION,
    "StreamingMovies": INTERNET_OPTION,
    "Contract": ["Month-to-month", "One year", "Two year"],
    "PaperlessBilling": YES_NO,
    "PaymentMethod": [
        "Electronic check",
        "Mailed check",
        "Bank transfer (automatic)",
        "Credit card (automatic)",
    ],
    "Churn": YES_NO,
}


def _between(low: float, high: float) -> pa.Check:
    return pa.Check.in_range(low, high, name="business_rule:plage", error="business_rule:plage")


def _mean_between(low: float, high: float) -> pa.Check:
    label = f"drift:moyenne hors [{low}, {high}]"
    return pa.Check(lambda s: low <= s.mean() <= high, name=label, error=label)


def _share_between(value: object, low: float, high: float) -> pa.Check:
    label = f"drift:part de {value} hors [{low}, {high}]"
    return pa.Check(lambda s: low <= (s == value).mean() <= high, name=label, error=label)


def _fresh(now: pd.Timestamp, max_age_hours: int) -> pa.Column:
    label = f"freshness:plus de {max_age_hours} h"
    limit = now - pd.Timedelta(hours=max_age_hours)
    return pa.Column(checks=pa.Check(lambda s: s.max() >= limit, name=label, error=label))


def telco_contract(now: pd.Timestamp, max_age_hours: int = 24) -> pa.DataFrameSchema:
    columns = {
        name: pa.Column(checks=pa.Check.isin(values, error="business_rule:modalité"))
        for name, values in TELCO_CATEGORIES.items()
    }
    columns["Churn"] = pa.Column(
        checks=[
            pa.Check.isin(YES_NO, error="business_rule:modalité"),
            _share_between("Yes", 0.15, 0.40),
        ]
    )
    columns |= {
        "customerID": pa.Column(unique=True),
        "SeniorCitizen": pa.Column("int64", pa.Check.isin([0, 1], error="business_rule:binaire")),
        "tenure": pa.Column("int64", _between(0, 100)),
        "MonthlyCharges": pa.Column(float, [_between(0, 150), _mean_between(50, 85)]),
        "TotalCharges": pa.Column(float, _between(0, 12_000)),
        "ingested_at": _fresh(now, max_age_hours),
    }
    return pa.DataFrameSchema(columns, strict=True)


def creditcard_contract(now: pd.Timestamp, max_age_hours: int = 24) -> pa.DataFrameSchema:
    columns = {f"V{i}": pa.Column(float) for i in range(1, 29)}
    columns |= {
        "Time": pa.Column(checks=pa.Check.ge(0, error="business_rule:temps négatif")),
        "Amount": pa.Column(float, [_between(0, 50_000), _mean_between(60, 120)]),
        "Class": pa.Column(
            "int64",
            [
                pa.Check.isin([0, 1], error="business_rule:binaire"),
                _share_between(1, 0.0, 0.01),
            ],
        ),
        "ingested_at": _fresh(now, max_age_hours),
    }
    no_duplicate = pa.Check(
        lambda df: not df.drop(columns="ingested_at").duplicated().any(),
        name="uniqueness:ligne",
        error="uniqueness:ligne",
    )
    return pa.DataFrameSchema(columns, checks=no_duplicate, strict=True)


CONTRACTS = {"telco": telco_contract, "creditcard": creditcard_contract}
