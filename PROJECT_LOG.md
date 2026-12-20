# Project Log: Bole vs. Yeka Apartment Pricing (Jiji Ethiopia)

Running record of the project: idea, decisions, every step, and results.
This log becomes the full project documentation at the end.

---

## 0. The idea

- **Problem:** Addis Ababa's online property market has no price transparency. Buyers and sellers can't tell whether an asking price is fair.
- **Goal:** use multiple linear regression as an **explanatory pricing engine** (not just a price predictor) for a real estate marketplace platform under development.
- **Data:** live Jiji Ethiopia property listings scraped in December 2026. This is a single snapshot with no history, so there is no time/forecasting component.

## 1. Scope (advisor guidance → decisions)

| Advisor advice | Decision |
|---|---|
| Test scrape first; data will be messy | Scraped ~24k listings (`jiji_ethiopia_all_24k.csv`), built a cleaning pipeline |
| Filter property types | Sale only (no rentals), residential only (no offices/shops), apartments only (no villas/houses) |
| Photo count could be a predictor | Added `photo_count` (see Step 1, photo backfill) |
| Don't encode many regions; use one region or two separate regressions | Two separate regressions: **Bole** and **Yeka** |
| Check sample size | Bole **1,494** rows, Yeka **411** rows after cleaning |

**Why Bole and Yeka:** they have the most clean apartment listings, and they are different markets. Bole is a commercial/expat/diaspora hub; Yeka (Ayat, CMC, Summit) is a growing residential/family corridor. Median price per sqm: Bole ~126k ETB, Yeka ~115k ETB.

## 2. Research questions (final wording)

| RQ | Question | How regression answers it | Platform use |
|---|---|---|---|
| RQ1 | What is the marginal % value of floor area, bedrooms, bathrooms and furnishing? | Coefficients of a log(price) model per region | "Suggested fair price" calculator |
| RQ2 | Does the furnishing premium differ between Bole and Yeka? | Compare coefficients + z-test for the difference; Chow test for "do the regions need separate models?" | Area-specific seller advice; justifies per-area models |
| RQ3 | Is photo count **associated** with asking price, holding size and features constant? | photo_count coefficient + p-value, controlling for lister type | Listing-quality nudges and ranking |
| Bonus | Which listings are priced well above/below the model's prediction? | Residuals (actual − predicted) | "Good deal" / "overpriced" / typo flags |

## 3. Method decisions

- **Target = log(price):** coefficients read as percentages; reduces skew.
- **statsmodels OLS** for p-values and confidence intervals (sklearn doesn't provide them); **sklearn 80/20 split** for R² / MAE / RMSE, matching the course format.
- **Furnishing as 2 dummies** (furnished, semi-furnished; baseline = unfurnished).
- **Leakage safeguards:** no price-derived inputs (`price_per_sqm`, `log_price`); deduplicate before splitting; drop missing values rather than impute with full-data statistics.


## 4. Progress log

### 2026-12-13 to 12-16: Scraping and first cleaning pass (done before this log)
- `scrape_all_jiji_properties.py`, `scrape_remaining.py` → `jiji_ethiopia_all_24k.csv`
- `cleaned_and_audited.py`: purchase/residential/apartment filters, sqm extraction, price & area bounds, dedup, 2–98% price-per-sqm trim → Bole 1,494 / Yeka 411.

### 2026-12-20: Data audit findings
- `photo_count` was broken: the search-page scrape only captured the thumbnail (≈1 for every listing), and the old backfill called `/api_web/v1/advert/<id>`, which returns 404.
- "Semi-Furnished" (568 rows) was being counted as unfurnished.
- `has_generator_or_lift` is only ~5% "yes" (text-based, weak signal).
- area / bedrooms / bathrooms correlate at r ≈ 0.62–0.65 → check VIF.

### 2026-12-20: Step 1, photo count backfill (in progress)
- Rewrote `backfill_photos.py` to read `count_images` from each listing page's embedded Nuxt data (`__NUXT_DATA__`), matched on the listing's own ID.
- Resumable cache: `photo_counts_cache.csv`. Polite 1–2 s delay between requests.
- Test on 6 listings: 5, 7, 8, 10, 11, 12 photos ✅
- Partial result (850/1,905): mean 7.6, median 7, range 1–21; 1 ad removed since scraping.

### 2026-12-20: Step 1, photo count backfill (DONE)
- Final: **1,861 / 1,905** listings have a real photo count (97.7%).
  - Bole: 1,467 rows, mean 7.5, median 7, range 1–20
  - Yeka: 394 rows, mean 7.2, median 6, range 1–21
- 44 listings (27 Bole, 17 Yeka) were delisted after the December scrape (Jiji now returns HTTP 410 "Gone"), so they can't be recovered. They will be excluded. Limitation note: *"44 listings (2.3%) were delisted before photo counts could be collected and were excluded."*
- Counts merged into all three clean CSVs; per-listing results in `photo_counts_cache.csv`.

### 2026-12-20: Decision: no data warehouse / star schema
- The project uses **one source table and one snapshot**, so a star schema  would add nothing to the regression. Agreed to skip it.

### 2026-12-20: Step 2, cleaning & preprocessing notebook (DONE)
- New notebook **`01_data_cleaning_preprocessing.ipynb`** rebuilds the whole pipeline from the raw 24k scrape, with a markdown explanation and row count for every step. Installed `statsmodels`, `ipykernel`, `nbformat`, `nbconvert`.
- Changes vs. the old `cleaned_and_audited.py`:
  - Missing core fields are **dropped, not median-imputed** (avoids invented rows and leakage).
  - The 2%/98% price-per-m² percentile trim is replaced by **fixed bounds (40k–350k ETB/m²)** plus new sanity rules: 1–6 bedrooms, bathrooms ≤ bedrooms + 2, 15–150 m² per bedroom.
  - Furnishing → **two dummies** (`is_furnished`, `is_semi_furnished`; baseline Unfurnished).
  - `lister_type` added (Agent / Developer / Owner / Unknown).
  - Renamed honestly: `mentions_amenity`, `has_title_deed`.
  - Leakage guard: asserts no price-derived inputs, no missing values, no duplicates.
- Discovered: the raw scrape has **no Property Type column**, so this version's apartment filter was keyword-based (fixed in Step 2b).
- 28 listings kept by the new rules had never been fetched for photos; all 28 fetched successfully.
- **Cleaning funnel:** 22,968 raw → 16,505 Bole/Yeka → 9,454 sale → 2,532 apartments → 2,419 core fields → 2,301 after sanity rules → 1,899 after removing **402 duplicate re-posts (17.5%)** → **1,856 with photo count**.
- Result of this version: Bole 1,466, Yeka 390 (superseded by the audit below).
- **VIF:** all predictors < 2.8 in both regions → multicollinearity is acceptable; area, bedrooms and bathrooms all stay.
- **Photo finding:** every clean listing has **≥ 5 photos** and ~32% have exactly 5, so Jiji appears to require about 5. RQ3 is therefore really "does going beyond the minimum go with higher asking prices?"

### 2026-12-20: Step 2b, audit of the cleaned output → fixes (DONE)
- **Apartment filter fixed.** Jiji's auto-generated title contains the property type ("3bdrm **Apartment** in…"). The keyword filter had **wrongly removed 422 real apartments** (315 because the text said "G+12" etc.) and wrongly kept 12 houses, 5 condos, 3 blocks of flats, 1 townhouse and 1 mini flat. Now: keep title type Apartment / Penthouse / Duplex; condos excluded as a separate market.
- **Duplicate rule extended:** same region + area + bedrooms + identical description catches re-posts with a changed price (15 more).
- **One output file** (`model_ready_bole_yeka.csv`, split by `region`); per-region files removed.
- `backfill_photos.py` restructured: the notebook writes `photo_candidates.csv`; the script fetches only those into the cache. 273 newly included listings fetched, all `ok`.
- **Final funnel:** 22,968 → 16,505 → 9,454 → 9,422 → 9,171 → **2,805 apartments** → 2,774 core fields → 2,597 sanity rules → 2,096 after **501 duplicates (19.3%)** → **2,050 with photo count**.
- Result after Step 2b: Bole 1,621, Yeka 429 (final numbers in Step 2c).

| | Bole | Yeka |
|---|---|---|
| Median price | 18.0M ETB | 15.0M ETB |
| Median area | 144 m² | 130 m² |
| Median ETB/m² | 130,000 | 114,833 |
| Furnished / Semi / Unfurnished | 32.7% / 30.4% / 36.9% | 47.8% / 21.2% / 31.0% |
| Median photos | 7 | 6 |

- Full step-by-step explanation of every iteration: **`DATA_CLEANING_REPORT.md`**.

### 2026-12-20: Step 2c, final audit: down payments and off-plan prices (DONE)
- 84 listings mention a down payment; they are ~16% cheaper per m². Reading them showed they are mostly **genuine off-plan developer prices** (full price, unfinished building), not down payments in the price field.
- New feature **`mentions_offplan`** (6.5% of rows; median 107.6k vs 127.5k ETB/m²) so the model compares them fairly.
- New rule **4.6**: drop listings whose description states a total contradicting the price field by >20% (2 rows).
- **Final model-ready data: Bole 1,620, Yeka 428 (2,048 rows × 18 columns).** VIF all < 2.9.

### 2026-12-20: Step 2d, final pre-analysis audit + class-slide check (DONE)
- Checked the pipeline against the course's *Data Preprocessing* slides (data dictionary, integration, cleaning, standardisation, missing data, discretisation) and the ethics slide. Full table: `DATA_CLEANING_REPORT.md` Section 6.5.
- **Houses posted as apartments:** 32 listings typed Apartment/Duplex/Penthouse are really villas or G+1–G+3 private houses (one is a bare plot, one is in Legetafo outside Addis). They made up most of the 250–600 m², 5–6-bedroom extremes. New **rule 4.7** (villa / service quarter / G+0–G+3 wording AND no apartment word in the description); all 32 checked by hand.
- **Near-identical re-posts:** new duplicate rule 3 (same specs, descriptions ≥ 90% similar) removed 30 more. Duplicates now total 530 (20.7%).
- **New control `is_penthouse_duplex`** (Bole 37, Yeka 10 units).
- **Data dictionary** added to the notebook (Section 10.2), plus documented reasons for **not** standardising (OLS doesn't change with scaling; % readability) or binning.
- Extreme but genuine luxury prices (Bole Atlas, Edna Mall, Rwanda area) are **kept**; their influence will be checked with Cook's distance in the modelling step instead of deleting them beforehand.
- **Final model-ready data: Bole 1,577, Yeka 412 (1,989 rows × 19 columns).** VIF all < 2.8.
- **Sample-size audit (Bole 1,577 vs Yeka 412):** no bias because the models are separate; Yeka has ~30 rows per predictor; its CIs will be ~2× wider (√(1577/412) ≈ 2); small Yeka subgroups (10 penthouse/duplex, 9 with 5–6 bedrooms) treated as controls; 5-fold CV added alongside 80/20 because the Yeka test set is only ~82 rows; no downsampling of Bole. Recorded in notebook Section 10.3 and the report (Section 9).
- **Open issue (team decision):** the GitHub repo is public and the raw scrape `jiji_ethiopia_all_24k.csv` is committed; ~680 descriptions contain phone numbers. *(Resolved for current files in Step 7c.)*

### 2026-12-20: Step 3, exploratory data analysis (DONE)
- New notebook **`02_exploratory_data_analysis.ipynb`** (12 sections, markdown interpretation after every chart, question mappings to RQ1–RQ3).
- **Target:** price skew 2.8 (Bole) / 3.1 (Yeka) → log(price) skew ≈ 0.1. Use `log_price`.
- **Floor area:** `log(area)` is straighter and fits better than raw area (R² 0.674 vs 0.646 Bole; 0.670 vs 0.589 Yeka). **Decision: use log(area)** → coefficient is an elasticity (slope ≈ 1.08 Bole, 0.99 Yeka alone).
- **Furnishing surprise:** raw price per m² is *not* higher for furnished units, and semi-furnished is the cheapest (Bole 137k / 119k / 132k for unfurnished / semi / furnished). Confounded by lister type: ~1/3 of semi-furnished listings are from developers (vs 4–10% otherwise), and developer units are cheaper per m². Only the controlled regression can answer RQ1/RQ2. Caveat: sellers may use the field for *finishing* rather than furniture; descriptions rarely say.
- **Photos:** price per m² rises from 125k (5 photos) to 150k (13+) in Bole, 111k → 137k in Yeka (Spearman 0.15 / 0.22). But agents post more photos and price higher; developers post the fewest and price lowest → `lister_type` must be controlled; report RQ3 as association.
- **Controls:** off-plan 10–17% cheaper per m²; penthouse/duplex 13–28% more.
- **Regions:** Bole ~13% more per m² (130k vs 115k, Mann-Whitney p ≈ 7e-18); furnishing mix differs (chi-square p ≈ 3e-8) → separate models; Chow test in Step 4.
- Checked possible cross-agent duplicates (same size/bedrooms, price within 1%): 141 pairs, mostly different projects → no new rule; recorded as limitation; Cook's distance will check influence.
- **Model for Step 4 (per region):** log(price) ~ log(area) + bedrooms + bathrooms + furnished + semi_furnished + photo_count + offplan + penthouse_duplex + title_deed + amenity + lister_type dummies.

### 2026-12-20: Step 3b, second audit of cleaning + EDA before modelling (DONE)
- **Condominiums posted as apartments:** 52 listings ("40/60 ኮንዶሚኒየም", "20/80") had the Apartment type. Condos are excluded by scope, so new **rule 4.8** removes them, with exceptions for price comparisons ("below condominium price") and landmarks ("behind Abem condominium", incl. the typo "behide"). All 4 exceptions checked and kept.
- **Text flags fixed after reading their matches:** `has_title_deed` no longer matches "digital parking"; `mentions_amenity` now catches Amharic spellings (ጀነሬተር, ሊፍቶች); `mentions_offplan` catches "construction more than 90%" and no longer flags "100% finished / immediate handover" or "material installed".
- **EDA fix:** photo-count chart had category tick labels that could be misaligned → discrete histogram. All EDA numbers recomputed (e.g. log(area) R² 0.66 vs 0.64 Bole, 0.65 vs 0.58 Yeka; slope 1.07 / 0.97; Spearman photos 0.16 / 0.23; Bole/Yeka per-m² medians 130k / 115k, p ≈ 3e-18). Conclusions unchanged.
- **Final model-ready data: Bole 1,538, Yeka 404 (1,942 rows × 19 columns).** VIF < 2.9. Report Section 6.6 documents this iteration.

### 2026-12-20: Step 4, regression modelling (DONE)
- New notebook **`03_regression_modelling.ipynb`**: question mappings, decision motivations, equation, diagnostics, % effect table + coefficient chart, accuracy, RQ1–RQ3 answers, resulting equations, sample prediction. Outputs saved in `results/` (coefficients, performance, Chow test, region z-tests).
- Model per region: log(price) ~ log(area) + bedrooms + bathrooms + furnished + semi_furnished + photo_count + offplan + penthouse_duplex + title_deed + amenity + lister type (baseline Agent). statsmodels OLS with **HC3 robust SEs** (Breusch-Pagan rejects equal variance in both regions, p < 0.001).
- **Fit:** R² 0.72 (Bole) / 0.70 (Yeka) on all rows. **Unseen listings:** 5-fold CV R² 0.71 / 0.65; median abs. error ≈ 14–16% of price. Yeka's single 80/20 split gives 0.50, but 200 random splits range 0.54–0.77 (median 0.67) → CV is the honest figure. Train vs CV gap: Bole 0.73/0.71, Yeka 0.73/0.65 (moderate, small sample).
- **Influence:** 85 (Bole) / 22 (Yeka) listings above 4/n, max Cook's D 0.018 / 0.103; refit without them keeps all directions; only Yeka bathrooms changes verdict (p 0.07 → 0.03). Keep all listings.
- **RQ1:** +10% area → +10.2% (Bole) / +9.5% (Yeka). +1 bedroom at same area −7.6% / −7.1%. +1 bathroom +8.5% / +6.1% (Yeka p ≈ 0.07). Furnished −1.5% (n.s.) / −5.7% (p ≈ 0.07): **no furnished premium**. Semi-furnished **−8.3% / −11.3%** (likely = unfinished interior).
- **RQ2:** furnishing coefficients do not differ between regions (z-test p 0.22 / 0.40). Classical Chow F = 7.8 (p < 0.001); robust Wald on slopes only p = 0.21 → regions differ in **price level**, not in feature valuations. Same apartment is **13.2% cheaper in Yeka** (95% CI −15.7% to −10.7%).
- **RQ3:** +1 photo → +1.0% (Bole) / +1.7% (Yeka), both p ≤ 0.001; shrinks slightly when lister type is controlled (1.16% → 0.99% in Bole). 5 → 10 photos ≈ +5% / +9%. Association, not causation.
- **Controls:** developers −18% / −8%, owners −15% / −13% vs agents; off-plan −12% / −8%; penthouse/duplex +11% / +22%.
- **Sample prediction:** 150 m², 3 bed, 2 bath, furnished, 8 photos, agent → Bole 20.9M (80% PI 15.1–29.0M), Yeka 17.2M (12.4–23.9M).

### 2026-12-20: Step 4b, third audit triggered by the platform's price flags (DONE)
- Reading the listings that the platform prototype flagged as "price far from the model" found **12 villas** from one seller who writes Amharic in Latin letters ("250km **vilaa** … garamey bet"), all in Yeka. Rule 4.7 now matches *vila / vilaa*. One "for sale/**rent**" ad also removed (rule 2.3).
- 3 listings that became the kept copy of a duplicate got their photo counts via `backfill_photos.py` (all ok).
- **Final model-ready data: Bole 1,540, Yeka 392 (1,932 rows).** All three notebooks re-run; every number quoted in their text re-checked. Report Section 6.7.
- **Effect on Yeka (big):** CV R² 0.65 → **0.74**; Breusch-Pagan p 0.0003 → 0.08; furnished −5.7% (p 0.07) → **−1.3% (n.s.)**; bathrooms now significant (+6.3%); photo +1.7% → **+1.1%** (p ≈ 0.02); penthouse/duplex +22% → +11%; region gap 13.2% → **11.3%**; slopes-only robust Chow p 0.21 → 0.64.
- **Updated headline results:** RQ1 area +10% → +10.2% / +10.0%; bedroom −7.8% / −5.3%; bathroom +8.5% / +6.3%; furnished −1.6% / −1.3% (both n.s.); semi-furnished −8.2% / −11.0%. RQ2: no difference in furnishing effects (z p 0.92 / 0.43); Yeka 11.3% cheaper for an identical apartment. RQ3: +0.98% / +1.10% per photo (5 → 10 photos ≈ +5% in both). Accuracy (5-fold CV): R² 0.72 / 0.74; median abs. error 16% / 13%.

### 2026-12-20: Step 7, platform application (DONE)
- New notebook **`04_platform_application.ipynb`**, using the same model formula as notebook 03 (a check confirms the coefficients match).
- **Fair-price calculator:** suggested price `exp(ŷ)` plus an **80% prediction interval**. Inputs outside the training range (25–600 m², 1–6 bedrooms, …) are refused. Example: 150 m², 3 bed, 2 bath, furnished, agent → Bole 20.9M (15.1–29.0M), Yeka 18.8M (14.0–25.1M).
- **Explanation chart:** shows the % effect of each feature compared with the typical listing in the region. Worded as associations ("listings like this are typically priced X% higher").
- **Sensitivity table:** "what if" scenarios (+15 m², +1 bathroom, +1 bedroom in the same space, furnishing, photos, owner vs agent).
- **Price flags:**
  - Based on **out-of-fold** predictions (5-fold CV) to avoid leakage: z = residual ÷ OOF residual SD (Bole 0.257, Yeka 0.230).
  - Rules: |z| ≤ 1.28 fair; above → priced high or priced low; |z| > 3 → "check: possible error".
  - Results are calibrated: fair 81.0% Bole and 80.9% Yeka (target 80%); priced high 189; priced low 165; check 14.
  - Most check listings are developer or off-plan promotions quoting a down payment or discount. Reading these flags led to the Step 4b audit (the vila listings).
- **Exported model:** `results/pricing_model.json` (18 KB) holds coefficients, covariance matrix, s², t value, flag thresholds and validation ranges. A pure standard-library predictor reproduces statsmodels' predictions and 80% ranges for all 1,932 listings, with a maximum relative difference of about 1e-14.
- **`results/listing_price_flags.csv`:** every listing with its OOF prediction, ratio, z and flag.
- **Repository hygiene (user request):** commit only project files. `kddm_lab/` (class reference material) is gitignored and was never committed; scratch build scripts stay outside the repo.

### 2026-12-20: Step 7b, interactive price checker (React app) (DONE)
- `app/` is a Vite + React app. Run it with `cd app && npm install && npm run dev`.
  - The user picks Bole or Yeka, enters the details and the asking price, and gets a verdict: **Fair price / Priced high / Bargain? / Check this price**.
  - It also shows the typical price, the fair range, a gauge, and "what moves the price" bars. Inputs are remembered in the browser.
- `npm run dev` and `npm run build` first copy `results/pricing_model.json` into the app (`scripts/sync-model.mjs`), so a refit in notebook 04 updates the app automatically.
- `src/pricing.js` uses the same flag rule as notebook 04 (z within ±1.28 is fair; beyond ±3 is check). Inputs outside the training range are refused.
- **Verified:** the app's prediction code reproduces the Python model for all 1,932 listings (maximum difference 5e-11 in log price). `npm run build` passes and the dev server serves the page.
- Four one-click examples are real listings, one for each verdict: Bole 144 m² at 18M → fair; Bole 150 m² furnished at 34M → priced high; Yeka 187 m² at 17M → bargain; Yeka 215 m² at 10M → check.
- `node_modules/`, `dist/` and the copied model file are gitignored.

### 2026-12-20: Step 7c, privacy fix: phone numbers removed from the repository (DONE)
- **User request:** sensitive information must not be in the repository.
- **Scan of every tracked file:** sellers' phone numbers were found in the raw scrape (755 cells) and the three Iteration 1 clean CSVs (59 / 44 / 15 cells). The model-ready data, results, notebooks and app have none.
- **`redact_contacts.py`** (new) masks Ethiopian mobiles and landlines (starting 0, 251 or +251) as `[phone removed]`. Prices and areas are never matched.
- **Files redacted:** all four CSVs, in place; only the affected cells changed.
- **Safety nets:** notebook 01 masks phone numbers right after loading and asserts none are left (Section 1.0); both scrapers redact before saving.
- **Local backup:** the unredacted originals are kept in `private/`, which is gitignored.
- **Verified:** after re-running notebooks 01–04, the model-ready data, coefficients and listing flags are byte-for-byte identical.
- **Documentation:** report Section 6.8, slide-check table, limitation 11 and reproduction steps updated.
- **Still open (team decision):** old commits in the Git history (on `main` and every branch) still contain the unredacted files. A full purge needs a history rewrite and force-push of all branches.

## 5. Next steps
- [x] Finish photo backfill and merge into clean CSVs
- [x] Step 2: cleaning fixes (furnishing dummies, drop missing, listing_by encoding, sanity rules, VIF)
- [x] Step 2d: final audit (houses, near-duplicates, data dictionary)
- [x] Step 3: EDA per region (`02_exploratory_data_analysis.ipynb`)
- [x] Step 3b: second audit (condominium rule 4.8, text-flag fixes, EDA chart fix)
- [x] Step 4: OLS models for Bole and Yeka
- [x] Step 5: diagnostics + test-set accuracy (in notebook 03)
- [x] Step 6: RQ2 z-test + Chow test (in notebook 03)
- [x] Step 7: platform outputs (`04_platform_application.ipynb`: calculator, flags, JSON model)
- [x] Star schema / data warehouse: not needed (single table, single snapshot)
- [x] Privacy: phone numbers removed from all current files (history purge = team decision)
- [ ] Final write-up (full documentation from this log)

---

## (2026-12-20)
- Cleaning is **complete** (final audit Step 2d done) on branch **`cleaning-notebook`** (not merged into `main`).
- Teammates have parallel branches:
  - `data-cleaning` (Asha): her cleaning scripts + a manual exclusion list. All 10 of her hand-checked listings are already excluded by our rules; she corrected 3 extra-zero price typos that our rules drop instead.
  - `estif'sbranch` (estifwonde1): a full OLS regression engine (`src/`, `outputs/`), built on the **old** clean CSVs.
- **Decision:** we build **our own complete pipeline** (EDA → modelling → platform outputs) on `model_ready_bole_yeka.csv`, independently of the two teammate branches.
- **Next step when we resume:** final write-up (full documentation from this log). Phone numbers are removed from all current files (Step 7c); still open as a team decision: whether to rewrite Git history to purge the old unredacted commits.
