# What explains apartment asking prices in Addis Ababa? Bole and Yeka

This KDDM regression study uses **December 2026 Jiji Ethiopia listings only**. It examines how advertised prices vary with apartment characteristics, whether furnishing associations differ between sub-cities and whether photo count adds information after adjustment. It cannot establish sale values, causal returns or future prices.

Read the [first-trial review and numerical findings](IMPROVEMENTS_DONE_AFTER_THE_1ST_TRIAL.md) and the [cleaning specification and data dictionary](DATA_CLEANING_REPORT.md). The [React demonstration](app/README.md) visualises the fitted equation.

## The idea behind the project

The median apartment on Jiji is advertised for **18 million birr in Bole and 15 million in Yeka** in our sample. What does that three-million-birr difference tell us? The median Bole apartment also has 19 m² more floor space. The two groups differ in furnishing and in who places the advertisements. A buyer comparing the two medians would be comparing different kinds of homes.

We use **hedonic regression** to separate these overlapping characteristics. For example, compare two 150 m² apartments with the same recorded features except for bedroom count. Then ask a different question about how closely the equation can estimate the advertised amount for a listing it has never seen. The first question motivates the coefficient tables. The second motivates the grouped tests and the interactive demonstration.

**Reading route** · [Research questions](#research-questions-and-answers) · [Study design](#how-the-study-works) · [Setup](#reproduce-the-study) · [Files](#where-to-look) · [Demo](#run-the-visualisation) · [Limits](#limits-and-responsible-use)

## Why Bole and Yeka apartment sales?

The advisor recommended separate regional comparisons. Bole (12,499 ads) and Yeka (4,006) are the two largest regions by listing count in the raw snapshot. The next largest has 1,418. We needed enough observations in each region to compare furnished, semi-furnished and unfurnished units after cleaning.

| Scope decision | Reason | Ads remaining |
|---|---|---:|
| Select Bole and Yeka | Compare two well-represented sub-cities | 16,505 |
| Keep residential sale and new-build categories | A purchase total and monthly rent measure different things | 9,454 |
| Check rental and commercial wording | Category labels can conceal mixed offers or business premises | 9,420 |
| Require an apartment unit and exclude studios | A house can include land value. A studio has no separate bedroom for the area-per-bedroom check | 2,920 |
| Validate measurements and prices, screen property wording and remove repeats | Keep comparable offers without giving repeated ads extra weight | 2,591 |
| Require a linked photo count | Compare gallery sizes on the same observations | 2,004 |

[Notebook 01, section 2](01_data_cleaning_preprocessing.ipynb) and the [detailed scope tables](DATA_CLEANING_REPORT.md#study-scope-and-the-reasons-behind-it) explain each exclusion, including the treatment of duplexes, penthouses and condominium schemes.

## Research questions and answers

### RQ1 · How do floor area, bedrooms, bathrooms and furnishing relate to price?

These estimates hold the other recorded characteristics fixed. The baseline for both furnishing comparisons is an unfurnished apartment. The intervals use uncertainty clustered by description group.

| Comparison | Estimated difference in asking price | Pointwise 95% interval |
|---|---:|---:|
| 10% more floor space | +10.26% | +9.68% to +10.83% |
| One more bedroom | −6.89% | −8.92% to −4.82% |
| One more bathroom | +7.81% | +5.16% to +10.53% |
| Furnished | −1.84% | −4.67% to +1.08% |
| Semi-furnished | −9.30% | −12.04% to −6.47% |

**Why would another bedroom be associated with a lower price?** A three-bedroom home often has more floor space than a two-bedroom home. Fix the size at 150 m² and a third bedroom may instead mean smaller rooms or less shared space. The listings do not tell us which layout buyers prefer or what a renovation would earn.

The furnished interval crosses zero. The semi-furnished difference is clearer, though the label may capture the stage of construction as well as the furniture. Developers place roughly a third of semi-furnished ads in each sub-city.

### RQ2 · Does the furnishing difference vary between Bole and Yeka?

We compare the furnished-to-unfurnished price ratio in Yeka with the corresponding ratio in Bole, then repeat for semi-furnished units. The estimated differences in those ratios are **+0.89%** and **−3.21%**. Both adjusted p-values are about 0.796. The evidence leaves room for differences in either direction.

This is separate from the overall regional price gap. With the same recorded attributes, the shared equation gives a Yeka estimate about 11.47% below Bole. It allows different starting levels while sharing the feature slopes.

### RQ3 · Do more photographs tell us anything after adjustment?

Each additional photo is associated with **0.98% higher asking prices** (95% interval +0.59% to +1.38%). A larger gallery may accompany better finishes or professional marketing. Uploading another picture has no demonstrated causal return.

To see how useful the count is, we fit the same model twice on the same listings and folds, once without photos. Including the count reduces mean absolute error by about 27,000 ETB in Bole and 32,000 ETB in Yeka. Those gains are small compared with the errors below.

The [eight primary tests](results/hypotheses.csv) use Holm adjustment at 5% across the three questions. The [revision report](IMPROVEMENTS_DONE_AFTER_THE_1ST_TRIAL.md) gives the regional estimates, alternative specifications and sensitivity checks.

## How the study works

1. **Construct a comparable sample.** Start with 22,968 national ads. Filter by location, sale wording and unit type, reconcile size and price, and remove high-confidence repeats. Of 2,591 eligible ads, 2,004 have linked listing-page counts. Keep the wider group for a separate check without photographs.
2. **Explore the composition.** Compare regional medians, then inspect area against log price. Log area fits better than raw area in both regions. The advertiser tables help explain why the raw furnishing groups differ.
3. **Estimate and test.** Ordinary least squares predicts natural log asking price from log area, rooms, furnishing, gallery size, unit type, wording, advertiser type and region. Separate fits allow regional comparisons. An interaction tests whether a feature's association changes by region.
4. **Check predictions.** Similar descriptions stay together throughout five-fold validation. Each ad receives an estimate from a model fitted without its group. Training data also determine the comparison range for each region and fitted price tier.
5. **Demonstrate the equation.** Refit on all linked ads for interactive use. Exponentiating the predicted log price gives a geometric estimate in ETB. The individual listing audit keeps the earlier held-out predictions.

### Validation and overfitting

The [Version 2 validation guide](VALIDATION.md) explains how we prevent leakage during fitting, split the sample, measure errors, check for overfitting and reproduce the results. It includes the holdout scores and a comparison of pooled regression with random forest.

Use the [development comparison](results/development_comparison.csv) for model decisions. Five grouped folds rotate through 1,603 development listings. The [partition file](results/partitions.csv) records folds 0 through 4 and reserves -1 for the 401 internal holdout listings. The [protocol](results/validation_protocol.json) records seed 42, preprocessing, predictors and estimator settings. Ridge learns its scaling on each training fold.

Compare training and validation log R², MAE and RMSE in [each fold](results/development_folds.csv). A positive log R² gap means the training score is higher. A positive MAE gap means predictions miss by more birr on validation rows. Check whether a gap persists across folds before concluding that a model overfits.

Only the fixed pooled regression receives a [holdout score](results/holdout.csv). The full-sample comparisons below, including the random-row diagnostic, reuse those listings for descriptive analysis. Keep them out of model selection. Earlier exploration covered this snapshot, so an independent assessment of future performance requires new listings.

### How accurate are the estimates across the full December sample?

| Region | Ads | Median area | Median asking price | Mean validation log R² | Mean absolute error |
|---|---:|---:|---:|---:|---:|
| Bole | 1,605 | 145 m² | 18M ETB | 0.712 | 4.22M ETB |
| Yeka | 399 | 126 m² | 15M ETB | 0.757 | 2.79M ETB |

The [benchmark](results/model_performance.csv) averages scores across folds. Log R² describes variation explained on a logarithmic scale. For a more practical check, about 59% of Bole estimates and 67% of Yeka estimates fall within 20% of the asking amount. The [coverage table](results/coverage.csv) combines the held-out rows before scoring, so its R² can differ slightly from the fold average.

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

### Read the notebooks without rerunning

Open the numbered links above in order to view the saved tables and figures. For an interactive session, open the repository root in a notebook editor, select the synced Python environment and run cells from the top. Each notebook imports local modules and expects the preceding data files to exist.

| Notebook | What to check visually | Why it matters |
|---|---|---|
| 01 | Missingness, before-and-after boxplots and the row ledger | Separate physical exclusions from missing photo links |
| 02 | Raw versus log area plots and advertiser shares by furnishing | Identify which factors overlap before adjusting for them |
| 03 | Residual trends, influence plots and coefficient intervals | Check where the fit is fragile and which estimates span zero |
| 04 | Points above and below the diagonal by region | Distinguish the direction of an error from whether it exceeds the band |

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

### Walk through one apartment

Enter a furnished Bole apartment advertised by an agent with 150 m², three bedrooms, two bathrooms and eight photos. Leave all wording flags off. Supply 22M ETB as the asking amount. Expect an estimate near **21.01M ETB**, with a range of **15.55M–28.37M**. The offer is around 4.7% above the estimate and inside the range. Switch only the region to Yeka and the estimate falls to about 18.60M ETB.

To inspect actual advertisements, open [listing flags](results/listing_price_flags.csv). Compare `price_etb` with `predicted_price`, then read `lower`, `upper` and `flag`. The `check` label takes priority when the absolute log gap exceeds three regional error standard deviations. Investigate the unit and the quoted total before interpreting any of the 13 large gaps.

## Limits and responsible use

- A row represents an advertisement. Similar wording helps group possible repeats, but the true number of distinct homes is unknown.
- Eligibility depends partly on price and successful photo linkage. The [cleaning report](DATA_CLEANING_REPORT.md) documents those choices and defines all 20 exported fields.
- The December snapshot cannot measure trends or validate future performance. Exact address, finish, building quality and legal status remain uncertain. Treat wording flags as evidence of what was written.
- About 79.9% of held-out offers in each region fall inside the empirical range. Coverage differs across subgroups. An individual comparison cannot establish a fair value or identify fraud.

## Troubleshooting

| Symptom | What to check |
|---|---|
| Local module missing | Start from the repository root and select the environment created by `uv sync --locked` |
| Model-ready CSV missing | Run notebook 01 before opening the later notebooks |
| Kernel fails to start | Check the selected Python environment and local loopback permissions |
| App shows an older estimate | Run notebook 04 and restart the Vite development server to refresh the copied JSON |
| App and listing CSV differ | Compare the same input values and remember that the CSV excludes the ad's group during fitting |
