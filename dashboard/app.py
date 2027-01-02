"""Tableau de bord : streamlit run dashboard/app.py"""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dashboard.score import load_history  # noqa: E402

st.set_page_config(page_title="Qualité des données", layout="wide")
st.title("Santé des données")

# En ligne, reports/ n'existe pas : on affiche l'instantané versionné
live = Path("reports/history.jsonl")
history = load_history(live if live.exists() else "dashboard/history.jsonl")
if not live.exists():
    st.caption("Instantané des dernières exécutions enregistrées.")
if history.empty:
    st.info("Aucune exécution. Lancez : python -m orchestration.flows --dataset telco")
    st.stop()

dataset = st.selectbox("Dataset", sorted(history["dataset"].unique()))
runs = history[history["dataset"] == dataset].sort_values("date")
last = runs.iloc[-1]

first, second, third = st.columns(3)
first.metric("Dernier score", f"{last['score']}/100")
second.metric("Dernier statut", last["statut"])
third.metric("Exécutions bloquées", f"{(runs['statut'] == 'Bloqué').sum()}/{len(runs)}")

st.subheader("Score dans le temps")
st.line_chart(runs, x="date", y="score")

st.subheader("Historique")
st.dataframe(runs.sort_values("date", ascending=False), hide_index=True)

report = Path("reports/drift") / f"{dataset}.html"
if report.exists():
    st.download_button("Télécharger le dernier rapport de drift", report.read_bytes(), report.name)
