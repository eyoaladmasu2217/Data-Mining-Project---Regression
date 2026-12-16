# Addis Ababa Apartment Pricing & Listing-Quality Engine (Bole vs. Yeka)

## 1. Executive Summary & Research Scope

Using **1,904 complete-case apartment-for-sale listings** scraped from Jiji Ethiopia (**Bole `n = 1,494`**, **Yeka `n = 410`**; 1 Yeka listing with an unavailable Jiji page excluded from `photo_count` models), we built an explanatory **Multiple Linear Regression (OLS)** pricing and listing-quality engine to answer three core marketplace questions:

1. **Q1 (Marginal Value of Core Features):** Floor area is the dominant price driver, with **+146,403 ETB/sqm** in Bole (`+10.87%` per `+10%` area, `p < 0.0001`) vs. **+97,945 ETB/sqm** in Yeka (`+9.25%` per `+10%` area, `p < 0.0001`). Holding floor area constant, adding extra **bathrooms** adds significant value (`+5.3%` / `+1.82M ETB` in Bole; `+6.1%` / `+2.28M ETB` in Yeka), whereas cramming extra **bedrooms** into the same square footage reduces price per sqm (`-5.8%` in Bole, `p < 0.0001`).
2. **Q2 (Bole vs. Yeka — Furnishing, Amenities & Neighborhood Pricing):**
   - **Why a one-size-fits-all Addis Ababa pricing formula fails:** Bole apartments carry an elasticity of **1.082** (increasing returns to scale — larger luxury units command higher ETB/sqm) vs. **0.928** in Yeka (slightly diminishing returns, `p = 0.059` in log-log; **+48,459 ETB/sqm steeper in Bole**, `p < 0.05` in ETB), and Bole developer listings trade at a **-11.0% discount** (`p < 0.0001`) vs. `-1.2%` in Yeka (`p = 0.008` interaction difference).
   - **Furnishing nuance (3-tier vs. binary):** Splitting Jiji's `Furnishing` field into `Unfurnished` (baseline), `Semi-Furnished`, and `Furnished` uncovers a key market insight: **`Furnished` vs. `Unfurnished` shows no statistically significant premium** in either Bole (`+0.72%`, `p = 0.65`) or Yeka (`-3.62%`, `p = 0.25`). Instead, **`Semi-Furnished` trades at a large, statistically significant discount** (`-5.42%` in Bole, `p = 0.0016`; `-12.20%` in Yeka, `p = 0.0003`) — driven heavily by developer/off-plan listings (36% of Bole and 30% of Yeka `Semi-Furnished` units are listed by Developers). Collapsing `Semi-Furnished` into binary `is_furnished = 0` artificially inflates Bole's apparent furnishing premium to `+4.60%` (`p = 0.0014`).
   - **Building amenities (`has_generator_or_lift`):** Directionally higher in Bole (`+1.89%`, `p = 0.43`) than Yeka (`+0.60%`, `p = 0.91`), though statistically imprecise because only ~5–6% of short Jiji preview descriptions explicitly mention lifts/generators.
3. **Q3 (Listing Quality — `photo_count`):** **Strongly confirmed in both sub-cities.** Holding floor area, rooms, furnishing, amenities, and seller type constant, each additional photo uploaded is associated with **+0.71% higher asking price (`+160k ETB`, `p = 0.0013`) in Bole** and **+1.45% (`+252k ETB`, `p = 0.0010`) in Yeka**. Non-linear tier analysis shows the payoff concentrates above Jiji's 5-photo minimum: listings with **11+ photos** command **+9.40% (`p < 0.0001`) in Bole** and **+19.11% (`p = 0.0004`) in Yeka** over `≤5` photos.

---

## 2. Modeling Methodology & Functional Form Validation

We estimate two complementary OLS specifications per sub-city, comparing a **Core Model** (`area`, `bedrooms`, 3-level `Furnishing`, `is_new_build`, `photo_count`) against a **Full Model with Controls** (+ `bathrooms`, `has_generator_or_lift`, `has_digital_map`, and `Listing by` seller dummies):

- **Hedonic Log-Log OLS (`log_price ~ log_area + X`):** Primary specification for percentage effects, statistical inference (**HC3 heteroscedasticity-robust standard errors**), and fair-value pricing benchmarks (back-transformed to ETB with Duan's smearing factor).
- **Linear Level-Level OLS (`price_etb ~ area_sqm + X`):** Secondary specification for direct marginal ETB/sqm and ETB-per-feature interpretation.

### Why Hedonic Log-Log Beats Log-Level and Linear OLS (5-Fold CV & Diagnostics)

Comparing 5-fold cross-validation (`scikit-learn`) across all three functional forms demonstrates why `log(price) ~ log(area)` is strictly superior for the marketplace pricing benchmark:

| Sub-City | Model | Specification | 5-Fold `log-R²` | 5-Fold ETB `R²` | 5-Fold RMSE (ETB) | 5-Fold MAE (ETB) | 5-Fold MAPE | 20% Holdout MAPE |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Bole** (`n=1,494`) | Full | Linear (`price ~ area`) | — | 0.7012 | 5,320,753 | 3,882,905 | 21.7% | 20.9% |
| **Bole** (`n=1,494`) | Full | Log-Level (`log_price ~ area`) | 0.6764 | 0.1892 | 8,648,928 | 4,366,345 | 22.8% | 21.7% |
| **Bole** (`n=1,494`) | **Full** | **Hedonic Log-Log (`log_price ~ log_area`)** | **0.7235** | **0.7100** | **5,242,184** | **3,753,296** | **20.7%** | **20.1%** |
| **Yeka** (`n=410`) | Full | Linear (`price ~ area`) | — | 0.5753 | 5,182,350 | 3,310,360 | 22.4% | 23.3% |
| **Yeka** (`n=410`) | Full | Log-Level (`log_price ~ area`) | 0.6104 | 0.0129 | 7,637,005 | 3,858,830 | 24.8% | 23.9% |
| **Yeka** (`n=410`) | **Full** | **Hedonic Log-Log (`log_price ~ log_area`)** | **0.7066** | **0.6027** | **4,890,685** | **3,134,126** | **20.7%** | **20.7%** |

*Key methodological finding:* Regressing `log_price` on linear `area_sqm` implies exponential price growth on large apartments (400–600 sqm), causing severe ETB back-transformation errors (`R² = 0.19` in Bole, `0.01` in Yeka). Using `log(area_sqm)` solves this completely, lifting in-sample `R²` to **0.730 in both Bole and Yeka** and achieving the lowest RMSE, MAE, and MAPE (**20.7%**) in both sub-cities.

![Exploratory Distributions](figures/01_eda_distributions_bole_vs_yeka.png)

---

## 3. Core vs. Full Regression Results (Answering Q1–Q3)

### Model Fit Progression (Core → Full)
Adding structural and market controls (`bathrooms`, amenities, seller type) consistently improves fit in both sub-cities without multicollinearity issues (`max VIF ≤ 2.65`):
- **Bole (`log_price`):** `R²` rises from **0.7074** (`Adj R² = 0.7062`, AIC = `179.0`) in Core → **0.7298** (`Adj R² = 0.7276`, AIC = `71.9`) in Full.
- **Yeka (`log_price`):** `R²` rises from **0.7106** (`Adj R² = 0.7063`, AIC = `60.8`) in Core → **0.7297** (`Adj R² = 0.7215`, AIC = `44.8`) in Full.

### Side-by-Side Full Model Estimates (HC3 Robust Inference)

| Feature | Bole % Effect (Log-Log) | Bole `p` (HC3) | Bole Marginal ETB | Yeka % Effect (Log-Log) | Yeka `p` (HC3) | Yeka Marginal ETB | Pooled Diff `p` (Log-Log) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Floor Area** (`+10% sqm` / `+1 sqm`) | **+10.87%** | `<0.0001 ***` | **+146,403 ETB** | **+9.25%** | `<0.0001 ***` | **+97,945 ETB** | `0.059 .` |
| **Bedrooms** (per room, holding area) | **-5.80%** | `<0.0001 ***` | -1,399,285 ETB | -3.55% | `0.268` | -513,255 ETB | `0.503` |
| **Bathrooms** (per room) | **+5.33%** | `0.0001 ***` | **+1,817,174 ETB** | +6.10% | `0.071 .` | **+2,284,455 ETB** | `0.836` |
| **Furnished** (vs. Unfurnished) | +0.72% | `0.651` | -98,721 ETB | -3.62% | `0.246` | -925,618 ETB | `0.215` |
| **Semi-Furnished** (vs. Unfurnished) | **-5.42%** | `0.0016 **` | **-948,366 ETB** | **-12.20%** | `0.0003 ***` | **-2,045,753 ETB** | `0.062 .` |
| **New Build Category** | +2.91% | `0.610` | +528,860 ETB | +5.54% | `0.642` | +64,498 ETB | `0.844` |
| **Generator / Lift Mentioned** | +1.89% | `0.427` | +201,912 ETB | +0.60% | `0.909` | -58,813 ETB | `0.825` |
| **Digital Title Map Mentioned** | **-6.11%** | `0.0003 ***` | -1,396,534 ETB | +2.66% | `0.464` | -44,729 ETB | **`0.025 *`** |
| **Listed by Agent** (vs. Unspecified) | **+7.55%** | `<0.0001 ***` | **+1,823,407 ETB** | **+9.73%** | `0.0025 **` | **+1,406,361 ETB** | `0.557` |
| **Listed by Developer** (vs. Unspecified) | **-10.96%** | `<0.0001 ***` | **-2,369,538 ETB** | -1.16% | `0.733` | -559,785 ETB | **`0.008 **`** |
| **Listed by Owner** (vs. Unspecified) | **-8.16%** | `0.0070 **` | **-1,201,430 ETB** | -7.82% | `0.064 .` | -454,461 ETB | `0.946` |
| **Photo Count** (per photo) | **+0.71%** | `0.0013 **` | **+160,451 ETB** | **+1.45%** | `0.0010 ***` | **+251,803 ETB** | `0.134` |

*(Full Core, Full, and Binary-Comparison tables saved in [ols_coefficients_all.csv](tables/ols_coefficients_all.csv) and [bole_vs_yeka_interactions.csv](tables/bole_vs_yeka_interactions.csv).)*

![Q1 & Q2 Coefficient Comparison](figures/02_q1_q2_coefficient_comparison.png)

### Deep Dive by Research Question

#### Q1: Marginal ETB & Percentage Value of Core Features
- **Floor area** dominates pricing: each additional square meter adds **~146.4k ETB** in Bole and **~97.9k ETB** in Yeka (holding all controls constant).
- **Bedrooms vs. Bathrooms (holding size constant):** In Bole, adding a bedroom *without* increasing total floor area is associated with **-5.80%** (`p < 0.0001`) because subdividing a fixed apartment footprint produces smaller rooms, whereas adding a **bathroom** (often signaling en-suite / modern layouts) adds **+5.33% (+1.82M ETB, `p = 0.0001`)**.
- **Seller Channel Effect:** A major practical discovery for a marketplace platform — **Agents list 7.6%–9.7% higher** than unspecified listings, while **direct Owners list ~8% lower** (`-8.2%` Bole, `-7.8%` Yeka), and **Bole Developers list -11.0% lower** (reflecting off-plan / installment payment discounts).

#### Q2: Bole vs. Yeka — Furnishing, Amenities & Sub-City Pricing Regimes
- **Furnishing:** Comparing the Binary model vs. the 3-Level model exposes an important pitfall:
  - Under the original **binary `is_furnished`** encoding (`Furnished` vs. `Unfurnished + Semi-Furnished`), Bole appears to have a significant **+4.60% (`p = 0.0014`)** furnishing premium vs. **+1.93% (`p = 0.49`)** in Yeka.
  - Once `Semi-Furnished` is separated out, **`Furnished` vs. `Unfurnished` is virtually zero in Bole (`+0.72%`, `p = 0.65`) and slightly negative in Yeka (`-3.62%`, `p = 0.25`)**. The real gap is that **`Semi-Furnished` apartments sell at a steep discount** (`-5.42%` in Bole, `-12.20%` in Yeka; pooled difference `p = 0.062`), largely because sellers and developers use Jiji's "Semi-Furnished" tag for **semi-finished / under-construction** units (35.8% Developer-listed in Bole vs. 6.9% for Unfurnished).
  - **Seller advice:** Buying furniture solely to raise an apartment's *sale* asking price does **not** reliably pay off in either Bole or Yeka (finished unfurnished luxury units command equal ETB/sqm). Instead, completing unit finishing (moving out of the "semi-finished/semi-furnished" tier) is where the 5%–12% value uplift lies.
- **Generator / Lift (`has_generator_or_lift`):** Positive in Bole (`+1.89%`) vs. flat in Yeka (`+0.60%`), but not statistically significant (`p = 0.43` / `p = 0.91`) because only 5–6% of short listing snippets explicitly mention it. Structured amenity checkboxes on your own marketplace will capture this cleanly without text-mining attenuation.

![Q2 Furnishing and Amenities](figures/03_q2_furnishing_and_amenities.png)

#### Q3: Listing Quality (`photo_count`) Impact Holding Size Constant
- Even after controlling for `log_area`, rooms, furnishing, amenities, and seller type, **`photo_count` is positive and highly significant in both sub-cities**:
  - **Bole:** **+0.71% per photo** (`95% CI: +0.28% to +1.14%`, `p = 0.0013`) ≈ **+160k ETB/photo**.
  - **Yeka:** **+1.45% per photo** (`95% CI: +0.59% to +2.31%`, `p = 0.0010`) ≈ **+252k ETB/photo**.
- **Non-linear Photo Tier Analysis (vs. Jiji's `≤5` photo baseline):**
  - Moving from `≤5` to `6–7` photos yields negligible gain (`+0.3%` Bole, `+1.9%` Yeka, both `ns`).
  - Moving to `8–10` photos shows a moderate rise (`+2.7%` Bole `p = 0.13`, `+6.7%` Yeka `p = 0.07`).
  - **Crossing 11+ photos delivers a sharp, highly significant jump**: **+9.40% (`p < 0.0001`) in Bole** (`n = 165`) and **+19.11% (`p = 0.0004`) in Yeka** (`n = 40`).
- **Interpretation caveat:** Because this is observational cross-sectional data, `photo_count` captures both a **signaling/trust effect** (high-effort listings attract serious buyers) and **unobserved visual quality** (better-finished apartments have more photogenic rooms to showcase). Either way, nudging sellers on your platform to upload **10–12+ well-lit photos** is a concrete, high-ROI listing-quality benchmark.

![Q3 Photo Count Effect](figures/04_q3_photo_count_effect.png)

---

## 4. OLS Assumption Diagnostics

| Sub-City | Model | Target | Max VIF | Breusch-Pagan `p` | Jarque-Bera `p` | Skewness | Excess Kurtosis | Max Cook's D |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Bole** | Full | `log_price` | **2.21** | `<0.0001` | **0.1050** | **-0.100** | **0.181** | **0.026** |
| **Bole** | Full | `price_etb` | 2.20 | `<0.0001` | `<0.0001` | 0.806 | 4.690 | 0.307 |
| **Yeka** | Full | `log_price` | **2.65** | `0.0029` | `<0.0001` | -0.586 | 1.093 | **0.091** |
| **Yeka** | Full | `price_etb` | 2.25 | `<0.0001` | `<0.0001` | 0.360 | 6.678 | 0.732 |

- **Multicollinearity:** All VIFs are **≤ 2.65** (well below the standard threshold of 5), confirming clean coefficient separation even with `log_area`, `bedrooms`, and `bathrooms` included together ([vif_diagnostics.csv](tables/vif_diagnostics.csv)).
- **Heteroscedasticity:** Breusch-Pagan rejects constant variance (`p < 0.01`), which is expected in real estate and directly handled by reporting **HC3 robust standard errors** throughout.
- **Residual Normality & Influence:** Transforming to `log_price ~ log_area` dramatically improves residual normality (Bole passes Jarque-Bera at `p = 0.105` with near-zero skew `-0.10`, and max Cook's D drops from `0.31–0.73` down to `< 0.10` in both sub-cities).

![OLS Diagnostics](figures/05_ols_diagnostics_bole_yeka.png)

---

## 5. Practical Marketplace Engine: Pricing Benchmark & Deal Flagger

Using each sub-city's Full Hedonic Log-Log OLS model (with Duan's smearing factor `1.030` and exact **90% OLS prediction intervals**), every listing is scored in [scored_listings_benchmark.csv](tables/scored_listings_benchmark.csv) using two complementary criteria:
1. **±15% Fair-Value Band:** Flags listings priced more than 15% below or above model fair value.
2. **90% Prediction Interval (PI):** Flags statistically extreme outliers falling completely outside the 90% PI.

### Market Flag Distribution (`n = 1,904`)

| Sub-City | Combined Deal Flag | Listings | Share | Median Asking (ETB) | Median Fair Value (ETB) | Median % Diff |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| **Bole** | Strong Undervalued Deal (`<-15%` & `<90% PI`) | 70 | 4.7% | 9,975,000 | 17,524,210 | -41.2% |
| **Bole** | Moderately Undervalued (`<-15%`, inside PI) | 339 | 22.7% | 14,175,000 | 18,499,490 | -23.5% |
| **Bole** | **Fairly Priced (`±15%`)** | **740** | **49.5%** | 17,500,072 | 17,941,900 | -2.5% |
| **Bole** | Moderately Overpriced (`>+15%`, inside PI) | 265 | 17.7% | 25,000,000 | 19,417,410 | +26.7% |
| **Bole** | Strong Overpriced (`>+15%` & `>90% PI`) | 80 | 5.4% | 28,717,500 | 17,801,890 | +55.7% |
| **Yeka** | Strong Undervalued Deal (`<-15%` & `<90% PI`) | 22 | 5.4% | 8,750,000 | 17,507,630 | -47.7% |
| **Yeka** | Moderately Undervalued (`<-15%`, inside PI) | 74 | 18.0% | 10,000,000 | 13,810,680 | -23.3% |
| **Yeka** | **Fairly Priced (`±15%`)** | **226** | **55.1%** | 15,000,000 | 14,734,670 | +0.4% |
| **Yeka** | Moderately Overpriced (`>+15%`, inside PI) | 79 | 19.3% | 20,500,000 | 15,868,900 | +28.1% |
| **Yeka** | Strong Overpriced (`>+15%` & `>90% PI`) | 9 | 2.2% | 28,000,000 | 18,601,220 | +54.4% |

*Real-world validation:* Top `Strong Undervalued Deal` alerts in Bole immediately surface **government 40/60 condominiums** and **cooperative (`የማህበር`) apartments** (e.g., 112 sqm 3bdrm in 40/60 at 7.0M ETB vs. 16.3M fair value), while `Strong Overpriced` alerts catch **prime Bole Atlas** asks and likely data-entry anomalies (e.g., 50 sqm listed at 11.0M ETB). Adding structured micro-location and building-class tags (`40/60`, `CMC`, `Bole Atlas`, `Kazanchis`) on your platform is the natural next step to tighten the ~20.7% MAPE even further.

![Pricing Benchmark](figures/06_pricing_benchmark_actual_vs_predicted.png)

### How to Run the Pipeline & Interactive Price Estimator

```bash
# Re-run the complete OLS analysis, diagnostics, CV, charts, and deal scoring
uv run data-mining-project-regression run-all

# Estimate fair value & deal flag for a single apartment listing
uv run data-mining-project-regression estimate \
  --region Bole --area 140 --bedrooms 3 --bathrooms 2 \
  --furnishing Furnished --photos 10 --generator-or-lift \
  --asking-price 15000000
```
