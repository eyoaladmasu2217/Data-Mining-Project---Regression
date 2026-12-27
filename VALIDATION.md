# How Version 2 validates apartment asking-price estimates

The study uses 2,004 Jiji listings from Bole and Yeka in December 2026. The model estimates advertised apartment prices in Ethiopian birr (ETB). These data cannot establish sale prices or performance in a later month.

**Which results should I use?**

| Question | Evidence | Scope |
|---|---|---|
| Which models generalize well during development? | [Development comparison](results/development_comparison.csv) and [individual folds](results/development_folds.csv) | Five grouped folds on 1,603 listings |
| How did the fixed pooled regression perform on the reserved rows? | [Internal holdout](results/holdout.csv) | 401 listings excluded from development |
| How did performance vary across the December sample? | [Full-sample averages](results/model_performance.csv) and [fold scores](results/fold_scores.csv) | Rotating folds reuse all 2,004 listings. Use for description only. |
| What does the app use? | [Exported model](results/pricing_model.json) | A final fit on all 2,004 listings for demonstration |

The earlier Version 2 workflow already separated development and holdout rows, used grouped cross-validation and measured regression errors. This update adds explicit overlap checks, saved partition assignments, a model settings file, development averages, training errors, performance gaps and two tests. The refit produced the same application coefficients.

## 1. Keep test data out of training and model selection

**Why this matters.** Different ads can describe the same property. If two nearly identical ads land on opposite sides of a split, prediction may look easier than it would for a new property.

- [Cleaning](cleaned_and_audited.py) normalizes descriptions of at least 40 characters and groups connected matches at a character TF-IDF similarity of 0.90 or higher. Short descriptions stay separate. These groups approximate related ads. They cannot identify every shared building, seller or apartment.
- [Evaluation](evaluation.py) separates the holdout before comparing models. The predictor list excludes listing IDs, group IDs and both price columns. Each fitting step uses the training rows, including the regional median baseline and the mean and standard deviation used to scale Ridge inputs.
- The evaluator rejects overlapping rows and, in grouped runs, overlapping description groups. The fixed pooled regression with a regional indicator is the only model scored in the holdout report. Use development scores for any model decisions. The later random-row comparison deliberately relaxes grouping to investigate sensitivity.
- For the [listing audit](results/listing_price_flags.csv), each outer training set gets its own inner grouped predictions to calibrate price ranges. The scored listing's price plays no role in setting its range.

**What we verified.** The [tests](test_study.py) reproduce the saved split, reject a deliberately overlapping split and triple the holdout prices in a copy of the data. The fitted slopes and training MAE stay unchanged while the holdout errors increase. This checks isolation during fitting.

**Limit of the evidence.** The project had already explored December listings. Fixed eligibility rules screen on price and price per square metre, and description groups are constructed across the snapshot before splitting. The estimates therefore apply to this screened sample. An independent check would require fresh listings after freezing the rules and model.

## 2. Use grouped cross-validation

The first split from a five-fold `StratifiedGroupKFold` reserves 401 ads. A second five-fold split uses only the remaining 1,603. Both use seed 42, shuffle groups and balance regions as closely as the groups allow. Each development group serves as validation once and training four times. All ten model specifications use the same development partitions.

| Code in [partitions.csv](results/partitions.csv) | Bole | Yeka | Total ads | Description groups |
|---|---:|---:|---:|---:|
| −1 (holdout) | 321 | 80 | 401 | 375 |
| 0 | 256 | 64 | 320 | 301 |
| 1 | 256 | 64 | 320 | 302 |
| 2 | 258 | 64 | 322 | 303 |
| 3 | 257 | 63 | 320 | 300 |
| 4 | 257 | 64 | 321 | 303 |
| **Total** | **1,605** | **399** | **2,004** | **1,884** |

Join by `id` to [the analysis file](model_ready_bole_yeka.csv) to verify that each `group_id` has one partition code. The `fold` column in the full-sample scores belongs to a separate rotation. Development fold 0 and full-sample fold 0 contain different listings.

## 3. Measure prediction error in useful units

The regression predicts natural log asking price. Exponentiating the prediction gives a geometric price estimate. The [internal holdout results](results/holdout.csv) for the fixed pooled model are below.

| Region | Ads | Log R² | Price R² | MAE (ETB) | RMSE (ETB) | Median absolute % error | Within 20% |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bole | 321 | 0.718 | 0.723 | 4,174,560 | 6,632,460 | 15.4% | 62.6% |
| Yeka | 80 | 0.739 | 0.718 | 2,659,966 | 3,417,808 | 13.4% | 68.8% |

- **R²** compares squared error with predicting the sample mean on the same scale. Log R² evaluates the fitted target. Price R² gives expensive misses more influence.
- **Mean absolute error (MAE)** measures the average size of a miss in birr. **Root mean squared error (RMSE)** gives larger misses more weight. Bole's RMSE exceeds its MAE by about 2.46 million ETB, so large misses matter.
- **Median absolute percentage error** describes the middle relative miss. **Within 20%** counts estimates whose absolute error is at most one fifth of the advertised amount. For example, 201 of 321 Bole estimates met that threshold.
- The files also record median absolute error in birr, log RMSE and the shares within 10% and 30%. The `within_*` fields are fractions. Multiply by 100 for percentages.

## 4. Check for overfitting

For every model and region, compare training scores with validation scores on the same fold. The [development summary](results/development_comparison.csv) averages the five folds equally. The two gap columns use opposite subtraction orders so a positive number always means worse validation performance.

| Region and model | Train log R² | Validation log R² | R² gap | Train MAE (ETB) | Validation MAE (ETB) | MAE gap (ETB) |
|---|---:|---:|---:|---:|---:|---:|
| Bole, pooled regression | 0.7226 | 0.7122 | 0.0105 | 4,160,041 | 4,222,053 | 62,012 |
| Yeka, pooled regression | 0.7646 | 0.7368 | 0.0278 | 2,831,582 | 2,886,895 | 55,312 |
| Bole, random forest | 0.8221 | 0.7086 | 0.1135 | 3,317,368 | 4,201,655 | 884,287 |
| Yeka, random forest | 0.8378 | 0.7082 | 0.1296 | 2,215,639 | 3,006,688 | 791,049 |

`log_r2_gap` equals training R² minus validation R². `mae_gap_etb` equals validation MAE minus training MAE. Gaps use unrounded scores. Compare `train_rmse_etb` with `rmse_etb` to check large misses.

**Interpretation.** The forest fits training data more closely. On validation rows it improves Bole MAE by only about 20,400 ETB over pooled regression and worsens Yeka MAE by about 119,800 ETB. The pooled equation has smaller average gaps and provides interpretable coefficients for the research questions. Yeka has only 63 or 64 validation ads per fold. Its pooled log R² gap ranges from −0.140 to +0.215, so the average alone cannot rule out overfitting.

## 5. Reproduce the results

The [validation protocol](results/validation_protocol.json) records the split settings, predictor order, cleaning thresholds, solver and comparison parameters. [The cleaning report](DATA_CLEANING_REPORT.md) explains the eligibility rules, deduplication and photo linkage. The [model export](results/pricing_model.json) records the Python and library versions, file fingerprints and coefficients.

| Component | Recorded setting |
|---|---|
| Pooled regression | Least squares with an intercept, log area, rooms, furnishing, photo count, listing flags, advertiser type and a Yeka indicator |
| Ridge | Standardization within training folds, penalty 10 |
| Random forest | 100 trees, minimum 5 observations per leaf, seed 42 |
| Gradient boosting | 100 stages, depth 2, learning rate 0.1, seed 42 |
| Other comparisons | Regional median, area, structure, separate regional slopes, omitted photo count and curvature |

Run from the project root with Python 3.14 and uv. These commands refresh the saved notebooks and result files in place. The recorded run used Python 3.14.10.

```sh
uv sync --locked
uv run --locked python run_study.py 03 04
uv run --locked python -m unittest -v
```

This reproduces the validation update from the committed analysis file. To rebuild from the raw snapshot, omit `03 04` so all four notebooks run in order. [Notebook 03](03_regression_modelling.ipynb) computes the comparisons. [Notebook 04](04_platform_application.ipynb) refreshes held-out flags and exports the demo model. With app dependencies installed, run `npm --prefix app test` to check the demo against that export.

**Verification for this update.** Both notebooks ran successfully. All nine Python tests and four JavaScript tests passed. The two new checks are `test_development_isolation` and `test_holdout_prices_cannot_change_fit`. The app tests include all 24 exported examples.
