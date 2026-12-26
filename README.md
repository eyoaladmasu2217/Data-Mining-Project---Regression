# Apartment asking prices in Bole and Yeka

This KDDM regression study uses **December 2026 Jiji Ethiopia listings only**. It examines how advertised prices vary with apartment characteristics, whether furnishing associations differ between sub-cities and whether photo count adds information after adjustment. It cannot establish sale values, causal returns or future prices.

Read the [first-trial review and numerical findings](IMPROVEMENTS_DONE_AFTER_THE_1ST_TRIAL.md) and the [cleaning specification and data dictionary](DATA_CLEANING_REPORT.md). The [React demonstration](app/README.md) visualises the fitted equation.

## Reproduce the study

Run from the repository root with uv and Python 3.14. The lockfile and .python-version capture the tested environment. No scraping or credentials are needed. A full run refreshes the four notebooks and derived files in place. Save any separate experiments elsewhere first.

```sh
uv sync --locked
uv run --locked python run_study.py
uv run --locked python -m unittest -v
```

With an activated, synced environment, use `python run_study.py`. The installed command `data-mining-project-regression` runs the same checkout from its root. Each notebook starts in a fresh local kernel. To refresh only the model and demonstration after the first two steps, use `python run_study.py 03 04`. Keep Jupyter local and allow kernel communication on loopback.

| Order | Notebook | Main products |
|---|---|---|
| 1 | [Cleaning](01_data_cleaning_preprocessing.ipynb) | model_ready_bole_yeka.csv, regional extracts, audit funnel and sample selection |
| 2 | [Exploration](02_exploratory_data_analysis.ipynb) | Distributions, group sizes and bootstrap uncertainty |
| 3 | [Regression](03_regression_modelling.ipynb) | Hypotheses, diagnostics, grouped comparisons, bootstrap and selection sensitivity |
| 4 | [Demonstration](04_platform_application.ipynb) | Held-out flags, subgroup coverage and pricing_model.json |

The source CSV contains 22,968 ads. The final linked cohort contains 1,605 Bole and 399 Yeka ads. The shared-slope regression with a Yeka indicator has mean grouped log-price R² of 0.712 and 0.757 respectively. The corresponding mean absolute errors are 4.22 and 2.79 million ETB. Keep the regional estimates for the research comparisons.

## Where to look

- `cleaned_and_audited.py` implements eligibility, identity groups and all dataset exports. Running it alone rebuilds data only.
- `evaluation.py` implements feature design, folds, reference models, sensitivity, empirical bands and JSON export. `audit.py` contains supplementary checks.
- `results/hypotheses.csv` gives primary contrasts. `results/model_performance.csv` gives fold means. `results/coverage.csv` pools held-out predictions and breaks them down by subgroup.
- `results/listing_price_flags.csv` uses out-of-fold estimates. `results/pricing_model.json` uses the full sample and contains input fingerprints, coefficients, bounds and examples.
- `text_review.csv` is a small AI-reviewed set of wording labels. It is unsuitable as independent ground truth.
- The optional collection scripts are outside the analysis. Never merge a new collection into this snapshot. The raw file includes listing links and free text. Review rights and privacy before sharing source data. The app uses the numeric export only.
- The local course lab, private backups, virtual environment and build directories are outside the study.

## Run the visualisation

```sh
cd app
npm ci
npm test
npm run dev
```

Use `npm run build` for a local static build. No external service is needed to calculate estimates.
