"""Flow qualité : chargement, quality gate, drift, alertes."""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd
from prefect import flow, task

from chaos import SCENARIOS, SPECS, inject, load
from drift.report import compute_drift, split_reference
from expectations.gate import validate, write_report
from orchestration.alerts import send_alert

HISTORY = Path("reports/history.jsonl")


class QualityGateError(RuntimeError):
    """Échec critique : le pipeline doit s'arrêter."""


load_task = task(load, name="chargement", cache_policy=None)
drift_task = task(compute_drift, name="drift", cache_policy=None)


def _record(entry: dict) -> None:
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    with HISTORY.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


@flow(name="data-quality")
def quality_flow(dataset: str, scenario: str | None = None) -> dict:
    spec = SPECS[dataset]
    now = pd.Timestamp.now()
    reference, current = split_reference(load_task(spec, now=now))
    if scenario:
        current, _ = inject(current, spec, scenario)

    gate = validate(current, dataset, now)
    write_report(gate)
    entry = {"timestamp": now.isoformat(), "scenario": scenario, **gate.to_dict(), "drifted": []}

    if not gate.passed:
        rules = "; ".join(f"{f.column or 'table'} → {f.rule}" for f in gate.failures)
        send_alert(f"[CRITIQUE] {dataset} bloqué : {rules}")
        _record(entry)
        raise QualityGateError(f"{dataset} : quality gate en échec")

    result = drift_task(reference, current, spec)
    entry["drifted"] = result.drifted
    warnings = [f"{f.column} : {f.rule}" for f in gate.failures]
    if result.drifted:
        warnings.append(f"drift sur {', '.join(result.drifted)}")
    if warnings:
        send_alert(f"[AVERTISSEMENT] {dataset} : " + "; ".join(warnings))
    _record(entry)
    return entry


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=list(SPECS), required=True)
    parser.add_argument("--scenario", choices=list(SCENARIOS))
    args = parser.parse_args()
    try:
        quality_flow(args.dataset, args.scenario)
    except QualityGateError as exc:
        print(exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
