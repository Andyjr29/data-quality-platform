"""Calcule les résultats sur les données réelles et les inscrit dans le README."""

from pathlib import Path

import pandas as pd

from chaos import SCENARIOS, SPECS, inject, load
from drift.report import compute_drift, split_reference
from expectations.benchmark import detection_table
from expectations.gate import validate

START, END = "<!-- resultats:debut -->", "<!-- resultats:fin -->"
FACTORS = [1.05, 1.1, 1.25, 1.5, 1.8]


def replace_block(text: str, block: str) -> str:
    head, rest = text.split(START, 1)
    _, tail = rest.split(END, 1)
    return f"{head}{START}\n{block}\n{END}{tail}"


def table(headers: list[str], rows: list[list]) -> str:
    lines = [headers, ["---"] * len(headers), *rows]
    return "\n".join("| " + " | ".join(str(v) for v in line) + " |" for line in lines)


def number(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def build_results() -> str:
    now = pd.Timestamp.now()
    summary, decisions, sensitivity = [], {s: [f"`{s}`"] for s in SCENARIOS}, []
    for name, spec in SPECS.items():
        clean = load(spec, now=now)
        detected = detection_table(clean, spec, now)["detected"].mean()
        alerts = sum(
            bool(validate(clean.sample(5_000, random_state=i), name, now).failures)
            for i in range(20)
        )
        summary.append(
            [name, number(len(clean)), f"{detected:.1%}".replace(".", ","), f"{alerts} / 20"]
        )
        for scenario in SCENARIOS:
            passed = validate(inject(clean, spec, scenario)[0], name, now).passed
            decisions[scenario].append("Avertissement ou succès" if passed else "Bloqué")
        reference, current = split_reference(clean)
        column = spec.amount_column
        seen = []
        for factor in FACTORS:
            shifted = current.assign(**{column: current[column] * factor})
            result = compute_drift(reference, shifted, spec, "reports/sensitivity")
            seen.append("Oui" if column in result.drifted else "Non")
        sensitivity.append([name, f"`{column}`", *seen])

    factors = [f"×{f}".replace(".", ",") for f in FACTORS]
    return "\n\n".join(
        [
            f"Résultats générés le {now:%d/%m/%Y} par `dashboard/readme_report.py`.",
            "### Détection et fausses alertes",
            table(["Dataset", "Lignes", "Détection (10 seeds)", "Lots propres en alerte"], summary),
            "### Décision du quality gate par scénario (seed 42)",
            table(["Scénario", *SPECS], list(decisions.values())),
            "### Dérive du montant détectée par Evidently",
            table(["Dataset", "Colonne", *factors], sensitivity),
        ]
    )


def main() -> None:
    readme = Path("README.md")
    text = readme.read_text(encoding="utf-8")
    readme.write_text(replace_block(text, build_results()), encoding="utf-8")


if __name__ == "__main__":
    main()
