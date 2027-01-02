# Data Quality Platform — Contrôle qualité et détection de dérive

[![data-quality](https://github.com/Andyjr29/data-quality-platform/actions/workflows/quality.yml/badge.svg)](https://github.com/Andyjr29/data-quality-platform/actions/workflows/quality.yml)
[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://data-quality-platform-by-msja.streamlit.app/)

Contrôle de la qualité de deux jeux de données Kaggle, Telco Customer Churn (IBM) et Credit Card Fraud (ULB), et surveillance de leur dérive. La chaîne repose sur Pandera, Evidently, Prefect, Streamlit et GitHub Actions.

L'objectif est de détecter plus de 95 % des anomalies injectées, de bloquer le pipeline sur un échec critique, d'automatiser le rapport de dérive et de suivre les scores qualité dans un tableau de bord.

## Résultats

<!-- resultats:debut -->
Résultats générés le 02/01/2027 par `dashboard/readme_report.py`.

### Détection et fausses alertes

| Dataset | Lignes | Détection (10 seeds) | Lots propres en alerte |
| --- | --- | --- | --- |
| telco | 7 043 | 100,0% | 0 / 20 |
| creditcard | 283 726 | 100,0% | 0 / 20 |

### Décision du quality gate par scénario (seed 42)

| Scénario | telco | creditcard |
| --- | --- | --- |
| `rename_column` | Bloqué | Bloqué |
| `null_spike` | Bloqué | Bloqué |
| `duplicates` | Bloqué | Bloqué |
| `business_range` | Bloqué | Bloqué |
| `mean_drift` | Bloqué | Avertissement ou succès |
| `category_drift` | Bloqué | Avertissement ou succès |
| `stale_data` | Bloqué | Bloqué |

### Dérive du montant détectée par Evidently

| Dataset | Colonne | ×1,05 | ×1,1 | ×1,25 | ×1,5 | ×1,8 |
| --- | --- | --- | --- | --- | --- | --- |
| telco | `MonthlyCharges` | Non | Oui | Oui | Oui | Oui |
| creditcard | `Amount` | Non | Non | Non | Oui | Oui |
<!-- resultats:fin -->

### Analyse des écarts

| Objectif | État | Réserve |
| --- | --- | --- |
| Détection > 95 % | Atteint | Règles et anomalies conçues ensemble |
| Blocage sur échec critique | En place dans le flow Prefect | Workflow GitHub Actions à valider par un lancement |
| Rapport de dérive automatisé | Atteint | Référence et lot courant issus du même fichier |
| Tableau de bord | Disponible en local et dans Colab ; configuré pour Streamlit Community Cloud | En ligne, affiche un instantané |

## Architecture

```
Kaggle (Telco, Credit Card)        chaos (anomalies contrôlées)
             \                          /
              préparation et injection
                         |
                         v
           quality gate Pandera ──> échec critique : alerte Discord, arrêt
                         |
                         v
                 drift Evidently ──> avertissement Discord
                         |
                         v
          reports/history.jsonl ──> dashboard Streamlit
```

## Structure du dépôt

```
data-quality-platform/
├── .github/workflows/     # CI et quality gate quotidien
├── chaos/                 # datasets et injecteurs d'anomalies
├── dashboard/             # score, application Streamlit, rapport du README
├── data/                  # non versionné
├── drift/                 # modèle de référence et rapports Evidently
├── expectations/          # contrats Pandera et quality gate
├── notebooks/             # un notebook Colab par sprint
├── orchestration/         # flow Prefect et alertes
├── profiling/             # rapports fg-data-profiling
├── tests/
├── pyproject.toml
├── LICENSE
└── README.md
```

## Utilisation

Les identifiants Kaggle (`KAGGLE_USERNAME`, `KAGGLE_KEY`) doivent être définis dans l'environnement.

### Installation avec `uv`

```bash
git clone https://github.com/Andyjr29/data-quality-platform.git
cd data-quality-platform
uv sync
uv run kaggle datasets download -d blastchar/telco-customer-churn -p data/raw --unzip
uv run kaggle datasets download -d mlg-ulb/creditcardfraud -p data/raw --unzip
uv run python -m orchestration.flows --dataset telco
```

### Installation avec `pip`

```bash
git clone https://github.com/Andyjr29/data-quality-platform.git
cd data-quality-platform
python -m venv .venv
source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install "evidently>=0.7,<0.8" "prefect>=3,<4" "pandera[pandas]" pandas scikit-learn streamlit kaggle pytest ruff
```

### Flow, dashboard et rapports

Dans l'environnement activé (ou avec le préfixe `uv run`) :

```bash
python -m orchestration.flows --dataset creditcard
python -m orchestration.flows --dataset telco --scenario null_spike   # démonstration de blocage
streamlit run dashboard/app.py
python -m dashboard.readme_report                                     # met à jour les résultats
```

### Contrôle qualité

```bash
ruff check . && pytest -q
```

### Notebooks

Sur Google Colab, ajouter les secrets `GITHUB_TOKEN` (avec le droit de modifier les workflows), `KAGGLE_USERNAME`, `KAGGLE_KEY` et, en option, `ALERT_WEBHOOK_URL`, puis exécuter les notebooks dans l'ordre des sprints.

## Intégration continue

`.github/workflows/quality.yml` lance le lint et les tests, puis le quality gate sur les données réelles (hors pull requests).

1. Dans **Settings → Secrets and variables → Actions**, créer `KAGGLE_USERNAME`, `KAGGLE_KEY` et `ALERT_WEBHOOK_URL`.
2. Le workflow s'exécute à chaque push sur `main`, chaque jour à 6 h UTC et à la demande.
3. Un lancement manuel permet d'injecter une anomalie.

## Déploiement du dashboard

Sur [Streamlit Community Cloud](https://share.streamlit.io) :

1. Créer une application à partir de ce dépôt, branche `main`.
2. Choisir `dashboard/app.py` comme fichier principal.
3. Les dépendances sont lues dans `dashboard/requirements.txt`, prioritaire sur `pyproject.toml`.

L'application en ligne affiche `dashboard/history.jsonl`, un instantané produit par le notebook du Sprint 4. Pour l'actualiser, relancer le notebook et pousser les changements.

## Méthodologie

- **Chaos :** 7 scénarios avec seed (colonne renommée, pic de nuls, doublons, plage métier, dérive de moyenne, dérive de catégorie, fraîcheur expirée).
- **Préparation :** `TotalCharges` converti en nombre (Telco) ; doublons de la source retirés (Credit Card) ; colonne `ingested_at` ajoutée.
- **Contrats :** schéma, complétude, unicité, règles métier et fraîcheur bloquent ; les dérives simples de lot avertissent.
- **Détection :** réussie si le type de contrôle attendu échoue sur la bonne colonne ; pour une catégorie inconnue, le rejet par règle métier compte aussi.
- **Drift :** régression logistique entraînée sur la référence ; distance de Wasserstein normée (numérique) et de Jensen-Shannon (catégories), seuil 0,1.
- **Score qualité :** 100, moins 50 par échec critique, moins 5 par avertissement ou colonne en dérive.

## Limites

- Les anomalies non prévues par les 7 scénarios ne sont pas mesurées.
- Les petites dérives peuvent passer sous le seuil, et les lots d'environ 1 000 lignes peuvent produire de fausses alertes de drift.
- La référence et le lot courant sont deux moitiés du même fichier : ce n'est pas un flux de production.
- Les dates d'ingestion sont simulées, les sources n'en fournissant pas.
- Le profiling porte sur 50 000 lignes au maximum.
- L'historique n'est pas conservé entre deux exécutions CI.
- Le dashboard en ligne n'est pas alimenté en continu.

## Auteur

**Anderson SIMO**
- GitHub : [@Andyjr29](https://github.com/Andyjr29)
- LinkedIn : [Anderson SIMO](https://www.linkedin.com/in/anderson-simo-987b7a227/)

## Licence

MIT pour le code.

Les données restent soumises aux conditions de réutilisation indiquées sur leur page Kaggle.
