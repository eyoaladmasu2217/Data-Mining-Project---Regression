# Apartment Asking Prices: Regression Analysis

This project studies apartment listings for sale in Bole and Yeka using the modelling data produced by [`01_data_cleaning_preprocessing.ipynb`](01_data_cleaning_preprocessing.ipynb). The current export contains 2,002 listings: 1,603 in Bole and 399 in Yeka. The analysis uses asking prices, not completed sale prices.

The preprocessing notebook is the source of truth for which listings and columns are included. The regression notebook checks that export, sets aside test data, compares four models, and uses multiple linear regression to address the research questions.

## Research questions and findings

The coefficient estimates below come from the training data. They describe adjusted associations with asking price while the other included features are held constant. They do not show that changing a feature causes a price change. Percent estimates and 95% OLS confidence intervals are based on the log-price model.

### RQ1: How are area, bedrooms, bathrooms, and furnishing associated with asking price?

| Feature comparison | Bole association (95% CI) | Yeka association (95% CI) |
|---|---:|---:|
| Floor area +10% | +10.65% (+9.98%, +11.33%) | +9.36% (+8.14%, +10.59%) |
| +1 bedroom, same area | −8.06% (−10.66%, −5.37%) | −5.10% (−10.32%, +0.42%) |
| +1 bathroom | +7.42% (+4.31%, +10.62%) | +8.30% (+2.21%, +14.75%) |
| Furnished vs. unfurnished | −2.94% (−6.30%, +0.55%) | −0.51% (−6.56%, +5.94%) |
| Semi-furnished vs. unfurnished | −7.63% (−11.03%, −4.10%) | −11.63% (−17.97%, −4.80%) |

The floor-area estimates are positive in both regions. The furnished estimates are imprecise and their intervals include zero. Furnishing status is what the listing reports; the dataset does not verify furnishing quality.

### RQ2: Does the furnishing association differ between Bole and Yeka?

The pooled regression tests region-by-furnishing interactions while controlling for the other recorded features. It gives no clear evidence of a regional difference for furnished listings (interaction p = 0.254) or semi-furnished listings (p = 0.860). Other feature associations are treated as common in this focused interaction model; the separate regional models used for RQ1 allow them to differ.

### RQ3: Is photo count associated with asking price after adjustment?

| Region | Estimated association per additional photo (95% CI) | p-value |
|---|---:|---:|
| Bole | +0.72% (+0.24%, +1.20%) | 0.004 |
| Yeka | +1.33% (+0.35%, +2.32%) | 0.008 |

Photo count has a positive adjusted association in both training fits. This does not mean that adding photos raises price; photo count may also reflect listing effort, presentation, or other unrecorded differences.

## Model comparison

Each region has its own 75/25 train/test split. Five-fold cross-validation is run only within the training portion. All candidates use the same folds. Lower validation RMSE is preferred; the test data is kept out of model selection.

| Region | Candidate | Training R² (mean) | Validation R² (mean) | Validation RMSE on log price (mean) | Validation MAE (million ETB) | Median absolute % error |
|---|---|---:|---:|---:|---:|
| Bole | Median baseline | −0.005 | −0.013 | 0.482 | 7.61 | 27.60% |
| Bole | Area-only linear regression | 0.668 | 0.663 | 0.276 | 4.64 | 18.08% |
| Bole | Multiple linear regression | 0.730 | **0.720** | **0.252** | **4.17** | **15.76%** |
| Bole | Shallow regression tree | 0.704 | 0.664 | 0.276 | 4.51 | 16.77% |
| Yeka | Median baseline | −0.006 | −0.007 | 0.445 | 5.16 | 27.30% |
| Yeka | Area-only linear regression | 0.703 | 0.681 | 0.244 | 2.91 | 14.66% |
| Yeka | Multiple linear regression | 0.767 | **0.723** | **0.229** | **2.75** | **13.77%** |
| Yeka | Shallow regression tree | 0.696 | 0.602 | 0.274 | 3.26 | 15.88% |

Multiple linear regression had the lowest mean validation RMSE in both regions, so it was selected for both. It also had lower validation RMSE than the area-only model in all five folds in each region. The shallow tree's training scores were better than its validation scores, with a larger gap in Yeka; this suggests weaker generalization for that candidate.

The selected models were then fitted on the full training portions and scored once on the held-out test portions:

| Region | Test listings | R² on log price | RMSE on log price | MAE (million ETB) | Median absolute % error |
|---|---:|---:|---:|---:|---:|
| Bole | 401 | 0.699 | 0.264 | 4.28 | 16.73% |
| Yeka | 100 | 0.761 | 0.237 | 3.40 | 15.53% |

## Method and reproducibility

- The outcome is `log_price`, supplied by the preprocessing notebook. `log_area = ln(area_sqm)` is derived with a fixed transformation.
- Predictors follow the preprocessing notebook's `MODEL_FEATURES`, with area represented as `log_area`. IDs, URLs, region, and price-derived fields are excluded from predictors.
- Candidates: median baseline, area-only linear regression, multiple linear regression, and a regression tree (the class decision-tree idea adapted to a continuous target) with depth 4 and at least 20 listings per leaf. These are four candidates total.
- Bole and Yeka are split separately with a 75/25 random split (seed 42). Five-fold cross-validation (seed 42) uses only the training portion.
- The lister-type encoder is fitted inside each cross-validation fold. The holdout test set is scored only after selecting a model using validation RMSE.
- Metrics include R² and RMSE on log price, MAE after converting predictions to ETB, and median absolute percentage error. Training and validation results are both reported to help identify overfitting.
- Coefficient intervals and p-values use the usual OLS calculations and assumptions. These are observational listing data and estimates should not be interpreted causally.

## Run the regression notebook

The project requires Python 3.14 or newer. From the project root, install the pinned environment and start Jupyter:

```bash
uv sync
uv run jupyter lab
```

Open `03_regression_modelling.ipynb` and run its cells from top to bottom. In VS Code, select the project's `.venv` as the notebook kernel. The notebook reads `model_ready_bole_yeka.csv`; run `01_data_cleaning_preprocessing.ipynb` first if that export needs to be regenerated. Dependencies are listed in [`pyproject.toml`](pyproject.toml) and pinned in [`uv.lock`](uv.lock).

The repository also contains a separate platform prototype in `04_platform_application.ipynb` and `app/`. That prototype is outside this model comparison; it should be updated before using these selected regression models in the app.

## Limitations

The outcome is the seller's asking price. Location within each sub-city, floor, view, building age, condition, and other details are not fully represented in the listing fields. The smaller Yeka sample gives less precise estimates. Cross-validation and a held-out test set help assess prediction on similar listings, but they do not make these results representative of all properties or future market conditions.
