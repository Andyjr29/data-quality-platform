"""Valide une livraison et bloque (code retour 1) en cas d'échec critique."""

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd
import pandera.pandas as pa

from chaos import SPECS, load
from expectations.contracts import CONTRACT_VERSION, CONTRACTS

BUILTIN_TYPES = {
    "column_in_dataframe": "schema",
    "column_in_schema": "schema",
    "dtype": "schema",
    "not_nullable": "completeness",
    "field_uniqueness": "uniqueness",
}


@dataclass(frozen=True)
class Failure:
    check_type: str
    column: str | None
    rule: str

    @property
    def severity(self) -> str:
        return "warning" if self.check_type == "drift" else "critical"


@dataclass(frozen=True)
class GateReport:
    dataset: str
    rows: int
    failures: list[Failure]

    @property
    def passed(self) -> bool:
        return not any(f.severity == "critical" for f in self.failures)

    def to_dict(self) -> dict:
        return {
            "dataset": self.dataset,
            "contract_version": CONTRACT_VERSION,
            "rows": self.rows,
            "passed": self.passed,
            "failures": [asdict(f) | {"severity": f.severity} for f in self.failures],
        }


def _classify(rule: str) -> str:
    if ":" in rule:
        prefix = rule.split(":", 1)[0]
        if prefix in {"business_rule", "drift", "freshness", "uniqueness"}:
            return prefix
    for key, check_type in BUILTIN_TYPES.items():
        if rule.startswith(key):
            return check_type
    return "schema"  # règle inconnue ou erreur d'exécution : bloquante


def validate(df: pd.DataFrame, dataset: str, now: pd.Timestamp | None = None) -> GateReport:
    now = pd.Timestamp.now() if now is None else now
    failures: set[Failure] = set()
    try:
        CONTRACTS[dataset](now).validate(df, lazy=True)
    except pa.errors.SchemaErrors as exc:
        for row in exc.failure_cases.to_dict("records"):
            rule = str(row["check"])
            column = row["column"]
            # Pour une colonne absente ou en trop, son nom est dans failure_case
            if rule.startswith("column_in"):
                column = row["failure_case"]
            column = None if pd.isna(column) else str(column)
            failures.add(Failure(_classify(rule), column, rule))
    return GateReport(dataset, len(df), sorted(failures, key=str))


def write_report(report: GateReport, out_dir: str = "reports/quality") -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{report.dataset}.json"
    path.write_text(json.dumps(report.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=list(CONTRACTS), required=True)
    args = parser.parse_args()
    report = validate(load(SPECS[args.dataset]), args.dataset)
    write_report(report)
    print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(main())
