"""Génère les rapports fg-data-profiling d'une livraison."""

from pathlib import Path

import pandas as pd
from data_profiling import ProfileReport


def profile_delivery(
    df: pd.DataFrame, name: str, out_dir: str = "reports", max_rows: int = 50_000
) -> Path:
    """Profile la livraison, sur un échantillon reproductible au-delà de `max_rows`."""
    title = f"Livraison : {name}"
    if len(df) > max_rows:
        title += f" (échantillon de {max_rows} lignes sur {len(df)})"
        df = df.sample(max_rows, random_state=42)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    report = ProfileReport(df, title=title, minimal=True)
    html = out / f"{name}.html"
    report.to_file(html)
    report.to_file(out / f"{name}.json")
    return html
