"""Lecture de l'historique et calcul du score qualité."""

import json
from pathlib import Path

import pandas as pd


def quality_score(entry: dict) -> int:
    critical = sum(f["severity"] == "critical" for f in entry["failures"])
    warnings = len(entry["failures"]) - critical + len(entry["drifted"])
    return max(0, 100 - 50 * critical - 5 * warnings)


def status(entry: dict) -> str:
    if not entry["passed"]:
        return "Bloqué"
    return "Avertissement" if entry["failures"] or entry["drifted"] else "OK"


def load_history(path: str | Path = "reports/history.jsonl") -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        return pd.DataFrame()
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        entry = json.loads(line)
        details = [f"{f['column'] or 'table'} : {f['rule']}" for f in entry["failures"]]
        details += [f"{column} : dérive" for column in entry["drifted"]]
        rows.append(
            {
                "date": pd.Timestamp(entry["timestamp"]),
                "dataset": entry["dataset"],
                "scénario": entry["scenario"] or "aucun",
                "lignes": entry["rows"],
                "statut": status(entry),
                "score": quality_score(entry),
                "détails": " | ".join(details),
            }
        )
    return pd.DataFrame(rows)
