# What Drives Apartment Prices in Addis Ababa? Bole vs. Yeka

**A data mining and regression project on Jiji Ethiopia apartment listings (December 2026 snapshot)**

The project scrapes about 23,000 property listings from [Jiji Ethiopia](https://jiji.com.et), cleans them down to 2,002 apartment listings for sale in two sub-cities (**Bole** and **Yeka**), and fits a log-price regression model for each sub-city. The model answers three research questions about what an apartment's features are worth. It then becomes a **fair-price engine** for a real-estate marketplace: it suggests a price, flags listings that look over- or under-priced, and runs in an interactive web app.

> **Which dataset do the results describe?** [Notebook 01](01_data_cleaning_preprocessing.ipynb) now exports **2,002 ads**. The saved analysis, model results and app outputs below describe the earlier **1,932-ad** dataset. See the [cleaning report](DATA_CLEANING_REPORT.md#7-the-final-pipeline-step-by-step) for the updated selection rules and counts.

---

## Contents

1. [The general idea](#1-the-general-idea)
2. [Research questions and answers](#2-research-questions-and-answers)
3. [How the pipeline fits together](#3-how-the-pipeline-fits-together)
4. [Repository layout](#4-repository-layout)
5. [Setup](#5-setup)
6. [How to run it](#6-how-to-run-it)
7. [How to use it](#7-how-to-use-it)
8. [How to check it visually](#8-how-to-check-it-visually)
9. [Method in more detail](#9-method-in-more-detail)
10. [Data dictionary](#10-data-dictionary)
11. [Limitations](#11-limitations)
12. [Privacy and ethics](#12-privacy-and-ethics)
13. [Troubleshooting](#13-troubleshooting)

---

## 1. The general idea

Property prices in Addis Ababa are hard to read: listings mix sale and rent, apartments and houses, real prices and down payments, and the same flat is often re-posted many times. Buyers and sellers have no easy way to tell whether an asking price is reasonable.

This project does three things:

| Goal | What it produces |
|---|---|
| **Understand** the market | The % effect of floor area, rooms, furnishing, photos, lister type and more on asking price, separately for Bole and Yeka |
| **Compare** the two sub-cities | Statistical tests of whether Bole and Yeka price features differently or only differ in overall level |
| **Apply** the model | A fair-price calculator, a price flag for every listing (fair / priced high / priced low / check), a JSON model file and a React web app |

The model is **explanatory first**: every coefficient has a plain meaning ("+1 bathroom at the same floor area is worth about +8%"), so it can explain a suggested price, not just output a number.

**Scope.** Apartments, penthouses and duplexes for sale in Bole (1,603 listings) and Yeka (399 listings). Studios, condominiums, houses, villas, rentals and commercial property are excluded. Prices are **asking prices**, not sale prices.

---

## 2. Research questions and answers

All effects are at a fixed floor area and holding the other features constant. Full tables are in `results/regression_coefficients.csv`.

### RQ1: What is the marginal value of floor area, bedrooms, bathrooms and furnishing?

| Feature | Bole | Yeka |
|---|---|---|
| Floor area +10% | **+10.2%** | **+10.0%** |
| +1 bedroom (same area) | **−7.8%** | **−5.3%** |
| +1 bathroom | **+8.5%** | **+6.3%** |
| Furnished (vs. unfurnished) | −1.6% (not significant) | −1.3% (not significant) |
| Semi-furnished (vs. unfurnished) | **−8.2%** | **−11.0%** |

Price rises almost one-for-one with floor area. At the same size, an extra bedroom *lowers* the price: the same space is cut into smaller rooms. Furnishing brings no premium, and "semi-furnished" listings are cheaper, mostly because developers selling new units at lower prices use that label.

### RQ2: Does the furnishing premium differ between Bole and Yeka?

**No.** The coefficient z-tests find no feature whose effect differs between the regions (furnished p = 0.92, semi-furnished p = 0.43). A Chow test shows the regions *do* differ (p < 0.001), but a robust Wald test splits that apart: the difference is in the **price level** (Yeka is about 11% cheaper for the same apartment), **not in the slopes** (feature effects only, p = 0.64). Results: `results/chow_test.csv`, `results/region_coefficient_tests.csv`.

### RQ3: Is the number of photos associated with asking price?

**Yes, weakly.** Each extra photo goes with about **+1.0% (Bole) and +1.1% (Yeka)** higher asking price, controlling for size and lister type. This is an association, not proof that adding photos raises the price.

### Model accuracy

| Region | R² (log price, 5-fold CV) | Median absolute % error |
|---|---|---|
| Bole | 0.72 | about 16% |
| Yeka | 0.74 | about 13% |

About a quarter of the price variation is unexplained, because exact location, floor, view, building age and condition are not in the listings. Full numbers: `results/model_performance.csv`.

---

## 3. How the pipeline fits together

```mermaid
flowchart LR
    A["Jiji Ethiopia<br/>listing API"] -->|scrape_all_jiji_properties.py<br/>scrape_remaining.py| B["jiji_ethiopia_all_24k.csv<br/>22,968 raw listings"]
    B --> C["01 Data cleaning<br/>& preprocessing"]
    P["backfill_photos.py<br/>photo_counts_cache.csv"] --> C
    C --> D["model_ready_bole_yeka.csv<br/>2,002 listings"]
    D --> E["02 Exploratory<br/>data analysis"]
    D --> F["03 Regression<br/>modelling"]
    E -.decisions.-> F
    F --> G["results/*.csv<br/>coefficients, tests, accuracy"]
    D --> H["04 Platform<br/>application"]
    H --> I["results/pricing_model.json<br/>results/listing_price_flags.csv"]
    I --> J["app/<br/>React price checker"]
```

Each step reads only files from the step before it, so the pipeline can be re-run from any point. The data files are committed, so **you do not need to scrape** to run the notebooks or the app.

---

## 4. Repository layout

```
.
├── 01_data_cleaning_preprocessing.ipynb   Step 1: raw scrape -> model-ready data (every rule explained)
├── 02_exploratory_data_analysis.ipynb     Step 2: charts and checks that shaped the model
├── 03_regression_modelling.ipynb          Step 3: OLS per region, diagnostics, RQ1-RQ3, accuracy
├── 04_platform_application.ipynb          Step 4: fair-price calculator, listing flags, model export
├── DATA_CLEANING_REPORT.md                Full story of the cleaning, iteration by iteration
├── README.md                              This file
│
├── jiji_ethiopia_all_24k.csv              Raw scrape (phone numbers removed)
├── photo_counts_cache.csv                 Real photo count per listing (from backfill_photos.py)
├── model_ready_bole_yeka.csv              Final clean data, 2,002 rows x 19 columns
│
├── results/
│   ├── cleaning_funnel.csv                Counts after each cleaning step
│   ├── scope_audit.csv, missing_data_audit.csv, outlier_audit.csv
│   ├── duplicate_audit.csv, text_features.csv
│   ├── regression_coefficients.csv        Every coefficient as a % effect, with 95% CI and p-value
│   ├── model_performance.csv              R², RMSE, MAE, median % error (80/20 split and 5-fold CV)
│   ├── region_coefficient_tests.csv       RQ2: z-test per feature, Bole vs. Yeka
│   ├── chow_test.csv                      RQ2: Chow test and robust Wald tests
│   ├── listing_price_flags.csv            A price verdict for each of the 1,932 listings
│   └── pricing_model.json                 The fitted models, ready for any platform
│
├── app/                                   Interactive React price checker (Vite)
│   ├── src/App.jsx                        The page
│   ├── src/pricing.js                     The model in JavaScript (reproduces statsmodels exactly)
│   ├── src/presets.js                     Real example listings, one per verdict
│   └── scripts/sync-model.mjs             Copies results/pricing_model.json into the app
│
├── scrape_all_jiji_properties.py          Scraper: all property categories, all of Ethiopia
├── scrape_remaining.py                    Scraper: resumes the categories not yet collected
├── backfill_photos.py                     Looks up each listing's real photo count
├── redact_contacts.py                     Removes phone numbers from any scraped file
│
├── cleaned_and_audited.py                 Shared cleaning rules and command to run Notebook 01
├── test_cleaning.py                       Cleaning rules and snapshot tests
├── jiji_bole_clean.csv, jiji_yeka_clean.csv, jiji_bole_yeka_clean.csv   Regional subsets and combined copy
├── before_vs_after_boxplots.png           Historical chart from the first cleaning script
│
├── pyproject.toml, uv.lock, .python-version   Python environment (uv)
└── src/data_mining_project_regression/    Package stub created by uv
```

---

## 5. Setup

### Requirements

| Tool | Version | Needed for |
|---|---|---|
| [Python](https://www.python.org) | 3.14 (see `.python-version`) | The notebooks and scripts |
| [uv](https://docs.astral.sh/uv/) | any recent version | Installing the exact Python packages (recommended) |
| [Node.js](https://nodejs.org) | 18 or newer | The web app only |
| [VS Code](https://code.visualstudio.com) with the Jupyter extension, or JupyterLab | any | Viewing and running notebooks interactively |

### Get the code

```bash
git clone https://github.com/eyoaladmasu2217/Data-Mining-Project---Regression.git
cd Data-Mining-Project---Regression
```

### Install the Python environment

**With uv (recommended):** installs the exact versions pinned in `uv.lock` into `.venv/`.

```bash
uv sync
```

**Without uv:** create a virtual environment and install the packages listed in `pyproject.toml`.

```bash
python -m venv .venv
# Windows:    .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install ipykernel matplotlib nbconvert nbformat numpy pandas requests scikit-learn seaborn statsmodels
```

### Install the web app

```bash
cd app
npm install
cd ..
```

---

## 6. How to run it

### Option A: run the notebooks interactively (best for reading and checking)

**VS Code:** open the project folder, open `01_data_cleaning_preprocessing.ipynb`, choose the `.venv` Python as the kernel (top-right "Select Kernel"), and click **Run All**. Repeat for 02, 03 and 04 **in that order**.

**JupyterLab:**

```bash
uv run --with jupyterlab jupyter lab
```

This opens a browser tab. Open each notebook in order and use *Run > Run All Cells*.

To rebuild and check only the cleaning outputs without rewriting the notebook, run these commands from the project root.

```powershell
uv run --locked python cleaned_and_audited.py
uv run --locked python -m unittest -v test_cleaning
```

### Option B: run the whole pipeline from the command line

Each command executes a notebook top to bottom and saves its outputs (tables and charts) back into the file:

```bash
uv run jupyter nbconvert --to notebook --execute --inplace 01_data_cleaning_preprocessing.ipynb
uv run jupyter nbconvert --to notebook --execute --inplace 02_exploratory_data_analysis.ipynb
uv run jupyter nbconvert --to notebook --execute --inplace 03_regression_modelling.ipynb
uv run jupyter nbconvert --to notebook --execute --inplace 04_platform_application.ipynb
```

(Without uv, activate `.venv` and drop the `uv run` prefix.)

| Notebook | Reads | Writes |
|---|---|---|
| 01 Cleaning | `jiji_ethiopia_all_24k.csv`, `photo_counts_cache.csv` | `model_ready_bole_yeka.csv`, three matching copies or subsets, six cleaning CSVs in `results/` and a local `photo_candidates.csv` |
| 02 EDA | `model_ready_bole_yeka.csv` | charts and tables inside the notebook only |
| 03 Modelling | `model_ready_bole_yeka.csv` | `results/regression_coefficients.csv`, `model_performance.csv`, `region_coefficient_tests.csv`, `chow_test.csv` |
| 04 Platform | `model_ready_bole_yeka.csv` | `results/pricing_model.json`, `results/listing_price_flags.csv` |

### Option C: run the web app

```bash
cd app
npm run dev
```

Open **http://localhost:5173** in a browser. `npm run dev` first copies the latest `results/pricing_model.json` into the app, so after re-running notebook 04, just restart it to use the new model.

To build a static site that can be hosted anywhere (GitHub Pages, Netlify, any web server):

```bash
npm run build      # output in app/dist/
npm run preview    # check the built site locally
```

### Optional: re-collect the data from Jiji

You only need this to refresh the snapshot. It makes thousands of requests with random pauses, so it takes hours; please keep the pauses so the site is not overloaded.

```bash
uv run python scrape_all_jiji_properties.py        # all categories -> jiji_ethiopia_all_24k.csv
uv run python scrape_remaining.py                   # resume categories that are not finished
# now run notebook 01: it writes photo_candidates.csv for listings without a photo count
uv run python backfill_photos.py photo_candidates.csv          # fetch real photo counts
uv run python backfill_photos.py photo_candidates.csv --test 5 # dry run: print 5 lookups, save nothing
```

Then re-run notebook 01 so it picks up the new photo counts, followed by 02, 03 and 04. The scrapers remove phone numbers before saving. For any other new file, run `uv run python redact_contacts.py <file>` before committing it (`--check` only counts, changing nothing).

---

## 7. How to use it

### 7.1 The web app: check one apartment's price

1. Start the app (`cd app && npm run dev`) and open http://localhost:5173.
2. Choose **Bole** or **Yeka**.
3. Enter the apartment: floor area (m²), bedrooms, bathrooms, furnishing, number of photos, who listed it (agent, developer, owner, unknown) and the tick boxes (off-plan / payment plan, penthouse or duplex, title deed, generator or lift).
4. Enter the **asking price in ETB**.
5. Read the verdict:

| Verdict | Meaning |
|---|---|
| **Fair** | Within the band where 80% of comparable listings fall (\|z\| ≤ 1.28) |
| **Priced high** | Clearly above what similar apartments ask (z > 1.28) |
| **Priced low / bargain** | Clearly below (z < −1.28): a real bargain, or a detail the model cannot see |
| **Check: possible error** | So far from the prediction (\|z\| > 3) that it is likely a typo, a down payment entered as the price, or a mis-categorised property |

The app also shows the **typical price** for that apartment and a bar chart of **what moves it** (each feature's % effect). Use the example buttons to load real listings, one per verdict. Apartments outside the range of the training data are refused, not extrapolated.

Here `z = (log(asking price) − predicted log price) ÷ the region's out-of-fold residual standard deviation`.

### 7.2 Notebook 04: the fair-price calculator in Python

Section 2 of `04_platform_application.ipynb` defines a calculator that takes an apartment's details and returns the suggested price with a range and a breakdown of how each feature moved it. Change the example inputs in that cell and re-run it to price any apartment.

### 7.3 The listing flags

`results/listing_price_flags.csv` holds a verdict for every listing in the data. Open it in Excel or Google Sheets and filter the `flag` column:

| Column | Meaning |
|---|---|
| `id`, `url`, `title` | The Jiji listing (the URL opens it) |
| `region` | Bole or Yeka |
| `price_etb` | Asking price |
| `predicted_price` | What the model expected, from a model that did **not** see this listing (out-of-fold) |
| `price_vs_prediction` | Ratio: 1.3 means 30% above the prediction |
| `z`, `flag` | The score and verdict (see 7.1) |

Out of 1,932 listings, about 81% are *fair*, about 10% *priced high*, about 9% *priced low* and 14 are *check: possible error*.

### 7.4 Using the model in another system

`results/pricing_model.json` is self-contained: the input definitions, valid ranges, one set of coefficients per region and the flag thresholds. Any language can use it:

```
predicted log(price) = intercept + Σ coefficient × feature
suggested price      = exp(predicted log price)
```

Notebook 04 Section 5.1 proves that predictions from the JSON file match statsmodels, and `app/src/pricing.js` is a worked example in JavaScript.

---

## 8. How to check it visually

There are four ways to see and verify the results without reading code.

### 8.1 On GitHub, with nothing installed

GitHub renders notebooks with their saved outputs. Click any `0X_*.ipynb` file in the repository to see every table and chart exactly as last run. Use `DATA_CLEANING_REPORT.md` for the cleaning story in plain text, and click any CSV in `results/` to see it as a searchable table. The pipeline diagram in Section 3 of this README is drawn by GitHub automatically.

### 8.2 Charts to look at in each notebook

| Notebook | Section | What you should see |
|---|---|---|
| **01 Cleaning** | Funnel and before/after tables | Rows dropping from 22,968 to 2,002, with the reason for each drop |
| | Before/after box plots | Extreme prices and sizes gone after the sanity rules |
| **02 EDA** | 3. Price or log(price)? | Price is strongly right-skewed; log(price) looks roughly bell-shaped, which is why the model uses log(price) |
| | 5. Size and price | A curved price-vs-area cloud that becomes a straight line on log-log axes |
| | 6. Room counts | Price rises with bedrooms overall, but not at a fixed size |
| | 7. Furnishing | Raw furnishing differences, and how lister type explains them |
| | 8. Photos and lister type | Developers post differently and price lower than agents |
| | 10. Bole vs. Yeka | Overlaid distributions: Yeka shifted lower |
| | 11. Correlation heatmap | No pair of inputs so correlated that it breaks the model |
| **03 Modelling** | 4.1 Diagnostics | Residuals vs. fitted: a shapeless cloud around 0. Q-Q plot: points close to the line |
| | 4.2 Cook's distance | Few influential listings, and the results hold without them |
| | 5. Coefficient bar chart | The % effect of each feature with 95% error bars, Bole and Yeka side by side. Bars whose error bars cross 0 are not significant |
| | 6. Actual vs. predicted | Points around the diagonal, and test R² stable over 200 random 80/20 splits |
| | 7. Training vs. test | Training and test scores close together (no overfitting) |
| **04 Platform** | 2.1 Explaining a suggested price | A bar chart of how each feature moved one apartment's suggested price |
| | 3.2b Asking vs. predicted, by flag | Listings coloured by verdict around the prediction line; the calibration table shows the fair band works for cheap and expensive apartments alike |
| | 4. Price sensitivity | A table of how the suggested price changes as area, rooms or photos change |

### 8.3 In the web app

Start the app and click each **example button**. Every one is a real listing, and each should give a different verdict (fair, priced high, priced low, check). Then change a single input and watch the typical price and the bar chart respond. For example, raising the floor area by 10% should raise the typical price by about 10%, matching RQ1.

### 8.4 Quick sanity checks you can do by hand

| Check | Where | Expected |
|---|---|---|
| Clean data size | open `model_ready_bole_yeka.csv` | 2,002 rows, with 1,603 in Bole and 399 in Yeka |
| Area effect | `results/regression_coefficients.csv` | "Floor area (+10%)" ≈ +10% in both regions |
| Model accuracy | `results/model_performance.csv` | R² about 0.70–0.75 |
| RQ2 | `results/chow_test.csv` | "slopes" p-value ≈ 0.64 (not significant) |
| Flags | `results/listing_price_flags.csv` | Most rows are `fair`; open a few `check` URLs to see why they stand out |
| Model export | notebook 04, Section 5.1 | "max relative difference" between JSON and statsmodels predictions ≈ 0 |
| No phone numbers | `uv run python redact_contacts.py jiji_ethiopia_all_24k.csv --check` | 0 numbers found |

---

## 9. Method in more detail

### Data cleaning (notebook 01)

The [cleaning report](DATA_CLEANING_REPORT.md) explains each rule. The [funnel](results/cleaning_funnel.csv) gives the counts for each sub-city.

| Step | Listings remaining |
|---|---:|
| Raw snapshot | 22,968 |
| Bole and Yeka | 16,505 |
| Sale and new-build categories | 9,454 |
| Apartment, penthouse or duplex sale after offer and studio checks | 2,985 |
| Required measurements present | 2,889 |
| Price, size, rooms and property checks passed | 2,609 |
| High-confidence repeats removed | 2,594 |
| Observed gallery count | **2,002** |

Matching price and layout alone can describe several units. We remove 15 high-confidence copies and flag uncertain matches for review. The [duplicate audit](results/duplicate_audit.csv) provides group IDs for downstream splitting. Of 592 eligible ads without a usable gallery count, 548 lack a lookup and 44 have a lookup without a count. The [missing-data audit](results/missing_data_audit.csv) records each outcome.

### Exploratory analysis (notebook 02)

EDA chose log(price) as the target and log(area) as the size measure, showed that the raw furnishing and photo effects are confounded by lister type (so lister type must be a control), and asked for 5-fold cross-validation and Cook's distance in the modelling step.

### Model (notebook 03)

One ordinary least squares (OLS) model per region:

```
log(price) = β0 + β1·log(area) + β2·bedrooms + β3·bathrooms
           + β4·furnished + β5·semi_furnished + β6·photo_count
           + β7·off_plan + β8·penthouse_or_duplex + β9·title_deed + β10·generator_or_lift
           + lister type (developer / owner / unknown, agent = baseline) + ε
```

- A coefficient b on a 0/1 or count feature means a (e^b − 1) × 100% change in price. The log(area) coefficient is an elasticity: +1% area → about +1% price.
- **statsmodels** gives coefficients, robust (HC3) standard errors, confidence intervals and p-values; **scikit-learn** gives the 80/20 split (seed 42) and 5-fold cross-validated R², RMSE and MAE.
- **Diagnostics:** residual plots, Q-Q plot, variance inflation factors on the exact model inputs, Cook's distance.
- **RQ2:** per-feature z-test on the Bole vs. Yeka coefficients, a Chow test, and robust Wald tests that separate the price level from the slopes.

### Platform (notebook 04)

Refits the final models, builds the fair-price calculator, scores every listing with **out-of-fold** predictions (each listing is priced by a model that never saw it), checks that the fair band is equally reliable across the price range, and exports everything to `results/pricing_model.json`.

---

## 10. Data dictionary

`model_ready_bole_yeka.csv` (2,002 rows × 19 columns):

| Column | Description |
|---|---|
| `id`, `url`, `title` | Listing identifiers |
| `region` | Bole or Yeka (a separate model is fitted for each) |
| `property_type` | Apartment, Penthouse or Duplex |
| `price_etb` | Asking price in Ethiopian birr |
| `log_price` | ln(price): **the regression target** |
| `area_sqm`, `bedrooms`, `bathrooms` | Size and layout |
| `furnishing`, `is_furnished`, `is_semi_furnished` | Furnishing as text and as two 0/1 dummies (unfurnished = both 0) |
| `photo_count` | Real number of photos on the listing |
| `lister_type` | Agent / Developer / Owner / Unknown |
| `mentions_amenity` | 1 if a generator or lift is mentioned |
| `has_title_deed` | 1 for deed or map wording such as ካርታ, without verifying ownership |
| `mentions_offplan` | 1 for payment or construction wording without explicit completion wording |
| `is_penthouse_duplex` | 1 if the unit is a penthouse or duplex |

The raw file `jiji_ethiopia_all_24k.csv` keeps every column the Jiji API returned, with phone numbers replaced by `[phone removed]`.

---

## 11. Limitations

1. **Asking prices, not sale prices.** Jiji does not publish transaction prices.
2. **One snapshot (December 2026).** No time dimension, so no trends or forecasts.
3. **Missing price drivers:** exact location, floor, view, building age and condition are not in the listings, which caps R² at about 0.7.
4. **Text-derived flags** only record what sellers chose to write; a missing mention is not proof of absence.
5. **Yeka is smaller** with 399 listings compared with 1,603 in Bole. Rare categories in Yeka have fewer observations for comparisons.
6. **Associations, not causes.** For example, adding photos to a listing will not necessarily raise its price.
7. **Bole and Yeka only**, and private apartments only (no condominiums). Do not apply the model to other sub-cities or property types.
8. **The same flat listed by different agents** with different descriptions cannot always be detected.

See `DATA_CLEANING_REPORT.md` Section 10 for the full list.

---

## 12. Privacy and ethics

- Sellers often write their phone number in the listing. **All phone numbers are removed** from every file in the repository (`redact_contacts.py`), notebook 01 masks them again on load, and the scrapers redact before saving. The unredacted backup lives only in a local, git-ignored `private/` folder.
- Old commits in the Git history still contain the unredacted raw file until the history is rewritten.
- The scrapers pause randomly between requests to keep the load on Jiji low. Use the data for research and education.
- A low price flag is a prompt to look closer, never an accusation against a seller.

---

## 13. Troubleshooting

| Problem | Fix |
|---|---|
| `uv: command not found` | Install uv (https://docs.astral.sh/uv/getting-started/installation/) or use the pip instructions in Section 5 |
| Python 3.14 not available | `uv python install 3.14`, or with pip use Python 3.12 or newer (untested but should work) |
| Notebook can't find a CSV | Run Jupyter from the project root; the notebooks use paths relative to it |
| Wrong kernel in VS Code | "Select Kernel" → Python Environments → `.venv` |
| Notebook 01 says some listings have no photo count | Use the saved cache to reproduce the snapshot. Check `results/missing_data_audit.csv` for missing lookups and unavailable counts. |
| The app shows old numbers | Re-run notebook 04, then stop and restart `npm run dev` |
| `npm run dev` fails | Check `node --version` is 18 or newer, then run `npm install` inside `app/` |
| Port 5173 in use | Vite picks the next free port and prints it; open that address |
