# Regression Study: Phase Plan

This plan treats `01_data_cleaning_preprocessing.ipynb` and its exported
`model_ready_bole_yeka.csv` as the source of truth. It does not rebuild the
cleaning rules or change the eligible sample.

## Questions

1. What adjusted percentage associations do floor area, bedroom count, bathroom
   count, and seller-reported furnishing status have with asking price?
2. Do the adjusted furnished and semi-furnished associations differ between
   Bole and Yeka?
3. Is photo count associated with asking price after accounting for the other
   recorded listing features?

These are questions about associations in advertised prices, not causal effects
or completed sale values.

## Data contract from notebook 01

At the start of this phase, `model_ready_bole_yeka.csv` contains 2,002 rows:
1,603 Bole and 399 Yeka, with the 19 columns exported by notebook 01.

- Target: `log_price`.
- Area input: `log(area_sqm)`, calculated deterministically from the cleaned
  `area_sqm` column.
- Other numeric inputs: `bedrooms`, `bathrooms`, `is_furnished`,
  `is_semi_furnished`, `photo_count`, `mentions_amenity`, `has_title_deed`,
  `mentions_offplan`, and `is_penthouse_duplex`.
- Categorical input: `lister_type`, with Agent as the reference group.
- `region` defines the Bole/Yeka analysis groups. It is not a listing-level
  price predictor in the separate regional models.
- Exclude `price_etb`, IDs, URLs, titles, audit/group fields, and any
  price-derived feature from predictors. `price_etb` is retained only for
  interpreting errors in ETB; `log_price` is the outcome.

Notebook 01 uses fixed eligibility limits and audits duplicates before handing
off the data. Keep those decisions fixed. Do not calculate new exclusion
thresholds or choose predictors using the final test set.

## Evaluation and leakage rules

- Make a reproducible 75/25 train/test split within each region, matching the
  class example, with a recorded random seed. The test rows stay untouched
  until the final check. Because the target is continuous, do not use the
  classification-only `stratify=y` option.
- Run five-fold cross-validation only inside the training portion. Use those
  validation results to compare the candidates and make any model choice.
- Fit encoders, scalers, and any other learned preprocessing inside each
  training fold. The cleaned data has no missing model fields, so do not add
  imputation without a reason.
- Compare training and validation performance to check for overfitting.
- Use regression metrics: R-squared on log price, RMSE on log price, MAE in
  ETB, and median absolute percentage error. Do not use classification
  accuracy, precision, recall, or ROC AUC for this numeric target.
- Record the split seed, feature set, model settings, and results. Choose using
  training cross-validation and simplicity; evaluate the chosen model on the
  untouched test set once, without revising the choice from that result.

## Candidate limit

Four candidates total, including the baseline:

1. Median-price baseline (`DummyRegressor`).
2. Simple linear regression using log area.
3. Multiple linear regression using the EDA and notebook 01 features. This is
   the main interpretable model for the research questions.
4. A shallow decision-tree regressor as a course-level adaptation of the
   decision-tree classifier taught in class.

Do not add Ridge, Random Forest, Gradient Boosting, or other model families to
this study unless the course material or instructor calls for them.

## Implementation phases

1. **Lock the study design.** Confirm the questions, source-of-truth data
   contract, leakage boundary, metrics, and four-candidate limit.
2. **Validate the modelling input.** Check the exported schema, region counts,
   complete fields, unique listing IDs, and allowed predictors.
3. **Set up evaluation.** Freeze the per-region holdout split and training-only
   cross-validation folds; record the seed and baseline.
4. **Fit simple linear regression.** Use log area as the only apartment feature
   and explain what this first model leaves out.
5. **Fit multiple linear regression.** Add the agreed controls and explain
   coefficients as adjusted associations.
6. **Answer RQ1.** Report area, room-count, and seller-reported furnishing
   effects with uncertainty and limitations.
7. **Answer RQ2.** Compare the furnishing associations between Bole and Yeka
   without using the test scores to choose the model.
8. **Answer RQ3 and fit the tree candidate.** Estimate the adjusted photo
   association; compare it with a shallow tree and inspect overfitting.
9. **Compare and report.** Compare all four candidates using training
   cross-validation, select by performance and simplicity, check the selected
   model once on the locked test set, then document findings and limits.

## Version note

The current CSV and cleaning report describe 2,002 listings. The top-level
README and the saved outputs in the older regression notebook refer to an
earlier 1,932-listing version. Rebuild regression results from the current
notebook 01 export; do not reuse those older numeric results as current
findings.
