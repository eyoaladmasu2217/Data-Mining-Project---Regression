# Data cleaning and preprocessing

## Scope and provenance

This study covers apartments advertised for sale in Bole and Yeka in December 2026. The source is a single Jiji Ethiopia snapshot. The study period comes from the project provenance. A date cannot be independently inferred for every advertisement. No later observations enter any calculation.

The national source is `jiji_ethiopia_all_24k.csv`. The name is historical. Its actual row count is 22,968. The supplied `photo_counts_cache.csv` contains listing-page counts keyed by advertisement ID. The original inputs are preserved. [Notebook 01](01_data_cleaning_preprocessing.ipynb) calls [the shared cleaner](cleaned_and_audited.py). All later notebooks consume `model_ready_bole_yeka.csv`.

## Eligibility ledger

The unit of analysis is an advertisement. Counts are cumulative. See [the machine-readable ledger](results/funnel.csv) for both regional columns at each step.

| Stage | Remaining | Removed at step |
|---|---:|---:|
| National source | 22,968 | — |
| Bole or Yeka | 16,505 | 6,463 |
| Sale or new-build category | 9,454 | 7,051 |
| Rental phrases excluded | 9,421 | 33 |
| Explicit commercial sale phrases excluded | 9,420 | 1 |
| Apartment, penthouse or duplex title | 2,930 | 6,490 |
| Exclude studio titles | 2,920 | 10 |
| Required structural data and asking amount | 2,886 | 34 |
| Positive asking amount and area bounds | 2,851 | 35 |
| Bedroom and bathroom consistency | 2,789 | 62 |
| Floor area per bedroom | 2,783 | 6 |
| Stated total consistency | 2,780 | 3 |
| Low-rise houses and villa wording | 2,734 | 46 |
| Condominium wording | 2,684 | 50 |
| Total and per-m² asking-price bounds | 2,606 | 78 |
| Conservative repeat removal | 2,591 | 15 |
| Linked model cohort | **2,004** | **587 outside the linked cohort** |

The wider cohort contains 2,103 Bole and 488 Yeka observations. All 1,605 Bole and 399 Yeka model observations have successfully collected photo counts. The wider cohort supports a separate structural model without this predictor. Its composition differs, so the matched-sample comparison is the appropriate test of incremental predictive information.

## Decisions and limitations

1. **Missingness.** Placeholders such as NO DATA become missing. Required values are asking price, floor area, bedrooms, bathrooms and furnishing. Missing advertiser identity becomes Unknown. That level may reflect different disclosure practices. No sample-wide median or outcome imputation is used.
2. **Eligibility.** Scope uses region, category, generated title and bilingual wording. Explicit commercial offers are separated from incidental terms such as storage. A listing advertising both sale and rent remains ambiguous and is excluded. Studio titles are excluded because the model assumes at least one bedroom.
3. **Size.** Parse the structured property-size field first. When absent, use the first recognised numeric area in the title and description, including sqm, m² and ካሬ. A multi-unit development can advertise several sizes. The first match may describe another unit.
4. **Physical screens.** Keep 25–600 m², one to six bedrooms, one or more bathrooms with at most two more bathrooms than bedrooms, and 15–150 m² per bedroom. These broad plausibility rules bound the study and can exclude unusual genuine homes. They are analyst choices rather than building standards.
5. **Advertised price.** Parse explicit total-price statements in millions. Exclude discrepancies greater than 20% relative to the text total. This tolerance accommodates rounding while screening substantial discrepancies. It has no independently measured optimum. Restrict total asking price to 1.5–500 million ETB and unit price to 40,000–350,000 ETB/m². These screens select on the outcome. See [sensitivity estimates](results/sensitivity.csv).
6. **Property language.** House and villa phrases are evaluated alongside apartment wording. Condominium scheme wording is screened with exceptions for certain landmarks and comparisons. Truncated or multilingual text can defeat either rule.
7. **Identity.** Normalise punctuation, case and spacing. A removal requires the same region, unit type, area, bedroom and bathroom counts, furnishing, price and identical normalised description of at least 40 characters. Keep a linked observation first, then the lowest ID. The 40-character minimum avoids treating a short generic headline as identifying evidence. It is a heuristic. See [decisions by ID](results/duplicates.csv).
8. **Validation groups.** Compute character three- and four-gram TF–IDF cosine similarity. Connect pairs at 0.90 or higher and assign every connected component its smallest ID. This threshold favours close wording over loose topical similarity. Chained matches can join dissimilar endpoints. Boilerplate can join unrelated units. Short texts remain singletons. The grouping uses text only and is computed before splitting so related rows can stay together. These vectors never enter the price model.
9. **Photographs.** Join the existing listing-page counts on unique IDs, require an integer count and preserve the full count as a predictor. Observed ranges are 5–20 for Bole and 5–21 for Yeka. Five is the observed minimum. No platform-wide minimum is assumed.
10. **Privacy.** Contact masking precedes text analysis. A second check counts phone-like and email-like patterns without displaying them. The prepared extracts omit raw titles, links and free text. Numeric IDs still permit linkage. Pattern checks cannot certify anonymity.

## Final data dictionary

| Field | Meaning and model use |
|---|---|
| id | Advertisement identifier, retained for reconciliation only |
| group_id | Text component used for folds, grouped uncertainty and resampling only |
| region | Bole or Yeka. Bole is the reference in the shared fit |
| property_type | Unit category extracted from the title |
| price_etb | Advertised total in ETB, used for filtering, outcome construction and evaluation |
| log_price | Natural logarithm of the asking price, the response |
| area_sqm | Floor area in square metres |
| furnishing | Seller's category. Unfurnished is the reference |
| lister_type | Agent reference, developer, owner or unknown |
| log_area | Natural log of area, used in the regression |
| bedrooms, bathrooms | Structured room counts |
| is_furnished, is_semi_furnished | Mutually exclusive furnishing indicators |
| photo_count | Listing-page photo count |
| mentions_offplan | Construction or prospective completion wording, with completion exceptions |
| mentions_payment | Installment, down-payment or payment-plan wording |
| is_penthouse_duplex | Penthouse or duplex category |
| has_title_deed | Historic field name for title-deed wording only. No verification of title |
| mentions_amenity | Generator or lift wording only |

The four named extracts contain the same 20-column schema. The combined compatibility copy is identical to the modelling CSV. Each regional CSV is an exact subset. Natural-log price and price per m² never enter the feature matrix.

## Verification

Run `python -m unittest -v` after the four notebooks. The checks reconcile regional files, assert group isolation, verify exported coefficients and source fingerprints, test the identity criteria and exercise the listing-page parser on a local fixture. [The revision report](IMPROVEMENTS_DONE_AFTER_THE_1ST_TRIAL.md) explains the statistical implications and the remaining limits.
