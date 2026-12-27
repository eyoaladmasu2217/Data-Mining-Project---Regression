# Improvements done after the 1st trial

## 1. What changed and why it matters

The first trial asked how selected apartment characteristics relate to asking prices in Bole and Yeka. It produced separate equations, a list of unusual offers and a React calculator. The revision keeps the research questions and changes how evidence is collected from the same source, how findings are tested and how predictions are explained.

**December 2026 is a constraint of the study.** All findings describe this one snapshot. The project does not claim to have tested a future period. No new advertisements were acquired for the revision. The supplied listing-page photo counts are used directly. The React application is a visual demonstration of regression in a realistic example. It has no role in determining a property's verified value.

| Decision | First trial | Revised study |
|---|---|---|
| Unit used for learning | Advertisement after broad duplicate screens | Advertisement after stricter evidence for deletion, with text groups for validation |
| Main linked sample | 1,932 ads, 1,540 Bole and 392 Yeka | 2,004 ads, 1,605 Bole and 399 Yeka |
| Source of prepared data | Two cleaning paths with different results | One implementation and four reconciled extracts |
| Main predictive equation | Two separate regressions | A shared log-price regression with a Yeka indicator |
| Regional research | Separate estimates and interaction tests | Retained, with cluster inference, adjustment for multiple tests and resampling |
| Validation | Random rows | Common grouped folds, a development comparison, an internal holdout and a random-row diagnostic |
| Price comparison | One constant error width per sub-city | Empirical log-error widths by region and predicted price third |
| User-facing meaning | A judgment about price fairness | A comparison with a fitted asking price |
| Study boundary | December snapshot | Same snapshot, explicitly reflected in the notebooks, model metadata and demo |

The revised sample has 72 additional observations. That is a **net** change. Different eligibility rules can remove and admit observations simultaneously. It would be incorrect to call all 72 recovered duplicates. The target, composition, feature definitions and fold construction also changed. Compare alternatives within this revision when attributing an improvement to a particular modelling choice.

### The main findings

At fixed recorded characteristics, 10% more area is associated with approximately 10.26% higher advertised price. The fitted Yeka level is about 11.5% lower than Bole. There is little evidence that the furnishing slopes differ between regions. One additional photograph is associated with approximately 0.98% higher asking price. None of these comparisons measures the proceeds of changing a real apartment or its advertisement.

The shared model gives mean grouped log-price R² of **0.712 in Bole and 0.757 in Yeka**. The mean absolute errors are **4.22 million and 2.79 million ETB**. These absolute errors are important context when viewing apparently precise figures in the app.

## 2. What the research can establish

### 2.1 Why a hedonic regression is appropriate

An apartment combines space, layout, furnishing and location. [Rosen's hedonic framework](https://www.journals.uchicago.edu/doi/10.1086/260169) motivates relating price to a bundle of characteristics. In this project observed listing characteristics stand in for a richer set of property attributes. Holding recorded area constant does not hold construction quality, view or street location constant.

The study uses asking prices because the source contains advertisements. [Real estate listings and their usefulness for hedonic regressions](https://link.springer.com/article/10.1007/s00181-020-01992-3) examines differences between listing and transaction data. It motivates an explicit distinction between the two targets. The paper does not supply a conversion from Jiji asking prices to Addis Ababa sale prices. No such discount is applied.

Local housing programmes also have different objectives and eligibility conditions. [Addis Ababa University's study of condominium affordability and adequacy](https://etd.aau.edu.et/items/3cab4235-fae3-4b64-8e41-51e93a41aeb9) provides context for treating programme housing as a separate research population. It does not validate the wording filters or supply numerical price thresholds for this study.

### 2.2 Constraints carried through to the conclusion

- **Time.** Period membership comes from the snapshot description. The source does not establish a dated history for each row. No seasonality, inflation adjustment, trend estimate, expiry schedule or future-price evaluation is inferred.
- **Platform.** The source observes Jiji advertisements. Other platforms, unadvertised sales and properties sold through personal networks are outside the sampling frame. No defensible sampling weights are available.
- **Location.** The regional control distinguishes two sub-cities. Neighbourhood, building identity, transport access, floor, age, finishing quality and verified amenities are insufficiently observed. These omitted characteristics can explain both residual error and part of a coefficient.
- **Identity.** An ID identifies an advertisement. Brokers may advertise the same apartment separately. Multiple units in the same development can have almost identical text. Grouping reduces one source of dependence without proving that all properties are unique.
- **Outcome.** The estimate describes a typical advertised amount on a geometric scale. There is no observed negotiated price, expert valuation, ownership audit or evidence about the eventual buyer.

The historical snapshot is sufficient for a cross-sectional study. A warehouse, live collection service or production forecasting system would answer different operational questions and is outside this revision.

## 3. One source of truth for cleaning

### 3.1 Conflicting exports

The earlier stand-alone cleaner produced 1,905 combined rows. The first modelling notebook produced 1,932. A collaborator choosing the apparently clean CSV could therefore obtain different results before fitting a model.

The retained entry point is [cleaned_and_audited.py](cleaned_and_audited.py). Notebook 01 calls its build function and displays the exact eligibility and identity code. The canonical output is [model_ready_bole_yeka.csv](model_ready_bole_yeka.csv). The combined compatibility CSV has the same values in the same order. The regional files are subsets with identical columns. The compatibility extracts now have a 20-column analysis schema. Older code expecting raw descriptions or URLs in those files must use the authorised source separately.

A test checks equality of the combined files and each regional extract. It also checks unique IDs, missing fields, joint constraints and the exclusion of price and identifiers from the predictors. The [cleaning report](DATA_CLEANING_REPORT.md) documents all columns and row counts.

### 3.2 Eligibility decisions

The national snapshot contains 22,968 advertisements. Region and sale-category filters leave 9,454 advertisements. Rental phrases, explicit commercial offers and apartment-title classification reduce that to 2,930. Ten studio titles are excluded. The study's room model assumes at least one separate bedroom. Converting every studio into a one-bedroom unit would change the meaning of that coefficient.

The first commercial screen could remove residential ads mentioning a store, office or nearby shop. English commercial terms now require explicit offer wording. This increases the chance of retaining a residential unit with storage. It can also retain an ambiguous mixed-use advertisement. Generated property titles and subsequent house and condominium screens supply further evidence.

The parser prefers the structured property-size value and supports m² in fallback descriptions. It uses the first recognisable area when several are present. A development advertising multiple layouts can still be ambiguous. The study does not infer legal boundaries or net usable area.

After complete structural fields, physical checks, stated-total comparisons, house and condominium screening, 2,684 ads remain. Price screens leave 2,606. A further 15 satisfy the conservative repeat definition. This yields a wider eligible cohort of 2,591.

### 3.3 How repeat evidence changed

The original exact key was region, area, bedrooms and asking price. In the original pre-removal data there were 480 later rows matching this key. Among matching groups, 87 had conflicting bathroom counts and 154 had conflicting furnishing. A group can contribute to both counts. The counts establish disagreement on observed features and cannot tell us how many underlying homes there were.

Consider two illustrative Bole advertisements for 150 m², three bedrooms and 20 million ETB. One describes two bathrooms and an unfurnished unit, the other three bathrooms and a furnished unit. Under the historical key one could disappear. The new rule retains both. If their text is very similar they may still enter the same validation fold.

The procedure now separates deletion from dependence.

1. Replace punctuation with spacing, normalise case and trim. Text shorter than 40 characters supplies too little evidence for a deletion.
2. Require agreement on region, property type, area, bedrooms, bathrooms, furnishing, price and the complete normalised description for removal.
3. Where the evidence matches, prefer a row with a linked photo count. Use the lowest ID as the deterministic tie breaker. The ID is an ordering device and carries no inferred date.
4. Record every candidate in [duplicates.csv](results/duplicates.csv). A repeat is removed. A spec match identifies a broad-key match that survived the stricter rule. The other rows are retained.
5. Independently compute cosine similarity of character three- and four-gram TF–IDF vectors. A similarity of at least 0.90 links descriptions. A connected component shares the minimum advertisement ID. The grouping can join price revisions and different layouts. It is deliberately more permissive than deletion.

Of the 2,606 eligible ads, 15 were marked repeat, 489 were retained broad-key matches and 2,102 were other retentions. The final 2,004 linked rows occupy 1,884 text groups. Eighty-four groups contain multiple linked rows. Text grouping is global so that very similar wording can stay together even across a regional boundary. The vectoriser is built once on candidate descriptions to establish identity groups. Neither the vectors nor group IDs enter the regression.

The practical risk runs in two directions. Templated advertising can group genuinely distinct units. Different descriptions of the same home can remain separate. The threshold is a transparent design choice. Establishing its precision would require independent property identities.

### 3.4 Sample selection and successfully collected photo counts

The photo predictor uses integer counts from the existing listing-page table. Every linked model row has a count. The revised eligibility screen is broader than the linked cohort. We keep these populations separate so a reader can distinguish the effect of a predictor from a change in sample composition.

| Population | n | Median asking price | Median area | Furnished | Unknown advertiser |
|---|---:|---:|---:|---:|---:|
| Bole linked | 1,605 | 18.0M | 145 m² | 32.3% | 45.7% |
| Bole additional eligible | 498 | 17.5M | 147 m² | 30.5% | 41.0% |
| Yeka linked | 399 | 15.0M | 126 m² | 45.6% | 37.1% |
| Yeka additional eligible | 89 | 15.0M | 126 m² | 55.1% | 33.7% |

The Yeka groups have the same medians but differ by roughly 9.5 percentage points in furnished share. Matching medians alone do not establish representativeness. [selection.csv](results/selection.csv) preserves the unrounded comparison.

The model retains Unknown as an advertiser category. There are 733 such rows in Bole and 148 in Yeka, or 881 of 2,004 overall. Treating every unknown advertiser as an agent would incorrectly force two distinct observed disclosure patterns into the same category. The indicator controls for recorded disclosure without identifying the underlying advertiser.

### 3.5 Text features and their validation

Installments and down payments are financial arrangements. A completed apartment can be available on a payment plan. The old combined flag could therefore make a financing association appear to be a construction discount. The new design contains separate construction wording and payment wording terms. A completed or immediately available unit has explicit exceptions in the construction rule. A generic mention of digital technology alone no longer establishes deed wording.

The [review sheet](text_review.csv) contains 20 AI-reviewed examples. Eight advertisements were sampled from the linked data and three examples were sampled from each of four flagged sets with seed 42. Each example was reviewed for all four concepts using the available description. The exercise was deliberately enriched for positives. It is a parser spot check, with neither human adjudication nor representative prevalence.

| Wording | Positive labels | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Payment | 3 | 1.00 | 1.00 | 1.00 |
| Construction | 4 | 1.00 | 0.75 | 0.857 |
| Generator or lift | 5 | 1.00 | 1.00 | 1.00 |
| Title deed | 5 | 1.00 | 1.00 | 1.00 |

The construction miss involves finishing-stage language. The review treated that as work still underway. The narrower rule did not. Results in [text_review_scores.csv](results/text_review_scores.csv) deliberately preserve this discrepancy. Tuning against a tiny review set and reporting the same examples as proof would obscure the ambiguity.

A positive label means the wording is present. Some advertisements refer to multiple projects or combinations of completed and unfinished apartments. A negative flag can mean silence, truncation or an unrecognised expression. The field named has_title_deed remains for compatibility and means a textual mention. It cannot verify an owner's documents.

## 4. Selection on price and sensitivity

### 4.1 Why this matters even with a clean feature matrix

Price and price per square metre are absent from the predictors. However, excluding unusually priced observations changes the conditional distribution being evaluated. A low test error on the screened cohort cannot establish performance on every raw advertisement. A model trained only on plausible outcomes should not classify an out-of-scope price as a particularly good opportunity.

The checks retain 25–600 m², one to six bedrooms, 15–150 m² per bedroom and at most two more bathrooms than bedrooms. The description-total check screens disagreements above 20% relative to the stated total. These are plausibility decisions for this study. The tests below vary total and unit-price windows and repeat policy. They do not independently validate every physical bound or text threshold.

### 4.2 What the alternative samples show

| Scenario | Bole n | Yeka n | Bole log R² | Yeka log R² | Bole MAE, M ETB | Yeka MAE, M ETB |
|---|---:|---:|---:|---:|---:|---:|
| Primary | 1,605 | 399 | .712 | .757 | 4.224 | 2.787 |
| Wider price screens | 1,605 | 399 | .712 | .757 | 4.224 | 2.787 |
| Narrower price screens | 1,575 | 395 | .733 | .767 | 3.909 | 2.754 |
| Broad four-field key | 1,571 | 396 | .711 | .757 | 4.113 | 2.801 |
| No repeat removal | 1,605 | 399 | .712 | .757 | 4.224 | 2.787 |
| Same linked rows without photos | 1,605 | 399 | .709 | .752 | 4.251 | 2.819 |
| Wider cohort without photos | 2,103 | 488 | .720 | .777 | 4.120 | 2.891 |

The primary window is 1.5–500M ETB and 40,000–350,000 ETB/m². The wider version uses 0.5–750M and 20,000–500,000. The narrower version uses 3–150M and 60,000–250,000. These scenarios vary two limits together. They cannot identify the isolated impact of one cutoff.

The wider screen admits no additional linked observations. That is a limitation on what the available sample can test. The narrower window drops 34 rows and increases R² in both regions. Selecting that window because it scores better would reward an easier prediction problem. The original primary limits therefore remain.

The broad key comparison changes only one component of the historical workflow. It does not recreate the entire first trial. Its 37 fewer linked rows demonstrate a consequence of the choice on the current data. Strict removal and no removal give the same linked counts and scores because the removed copies add no linked model observations. The importance of the new rule lies in what it preserves and in its auditability.

For photographs, compare the primary and matched rows. Adding photo count reduces mean absolute error by approximately 27,000 ETB in Bole and 32,000 ETB in Yeka. The overall errors are measured in millions. A statistically clear photo association can coexist with modest incremental predictive value. The wider cohort changes the population and folds. It cannot serve as a pure feature ablation. [sensitivity.csv](results/sensitivity.csv) also provides fitted coefficients for each scenario.

## 5. Exploratory analysis and the modelling decisions it supports

The exploratory notebook presents regional distributions before adjusting for composition. The same price per square metre can arise from different combinations of total price and area. Dividing by area and then comparing that ratio against area creates a shared denominator. The regression instead uses log asking price as the response and log area as an input. This leaves the area slope free to differ from one.

The photo-count bar chart now begins at zero. A baseline of four had visually enlarged differences between groups with means close to the observed minimum. Five is its own descriptive category because it is the observed endpoint. The groups 6–8 and 9–12 separate common intermediate gallery sizes. The last group pools counts of 13 or more so the tail is legible. The regression uses the numerical count. No platform rule is inferred from a histogram.

[eda_groups.csv](results/eda_groups.csv) adds the number of advertisements and description groups, median area, median price per square metre and descriptive 95% bootstrap bounds. Each category resamples whole text groups 400 times. This lets a reader distinguish a median supported by hundreds of observations from a median based on a handful. Bootstrapping a small number of observed units cannot reconstruct absent types of apartment.

The Yeka sample has only four penthouses and six duplexes. Bole has 18 and 19 respectively. Pooling these unit types into one indicator helps with sparse counts. It also imposes a common shift between these two special categories and ordinary apartments. The data cannot provide a stable, richly interacted valuation of each rare type.

A natural-log response makes proportional associations easier to interpret. Ordinary least squares does not require a normally distributed raw response. Residual plots, influence, variance and out-of-sample errors matter more than making a histogram symmetric. This distinction is the reason notebook 03 retains diagnostics and nonlinear alternatives.

## 6. Regional models, hypotheses and inference

### 6.1 Specification

For each advertisement, the primary equation predicts the natural logarithm of the advertised total. Its terms are an intercept, log area, bedrooms, bathrooms, two furnishing indicators, photo count, construction wording, payment wording, penthouse or duplex, title-deed wording, amenity wording, three advertiser indicators and the Yeka indicator. The reference listing is an unfurnished ordinary apartment in Bole advertised by an agent with the wording indicators off.

The common-slope model has 16 fitted coefficients including the intercept. A separate regional fit has 15 coefficients per region. Allowing a region interaction with every slope plus the intercept reproduces the two regional prediction equations. The comparison therefore tests whether the additional flexibility improves prediction while retaining the separate research fits.

The [shared coefficients](results/pooled_coefficients.csv) include standard errors clustered by text group and HC3 standard errors. HC3 addresses unequal residual variance in coefficient inference. Text-group covariance allows related observations within identified groups. Neither adjustment removes omitted-variable bias or accounts for all dependence between unidentified neighbouring properties.

### 6.2 How coefficients become percentages

For a one-unit increase in an ordinary numeric feature, the fitted percentage difference is 100 × (exp(β) − 1). For a 10% area increase it is 100 × (exp(β × log(1.10)) − 1). An indicator changes from zero to one against its reference category. An interaction comparison exponentiates a difference in log slopes, producing a ratio of regional multipliers. It is not a direct percentage-point subtraction of two premiums.

Exponentiating fitted log price estimates a conditional geometric-scale price. It can approximate a conditional median under appropriate residual assumptions. Recovering an arithmetic conditional mean would require a separate retransformation choice and validation. This study deliberately reports the geometric estimate without an untested smearing correction.

### 6.3 Primary tests

The eight two-sided contrasts form one family for the revised analysis. Under each null the named coefficient or interaction equals zero. The alternative permits a nonzero value. The rule rejects at a Holm-adjusted p-value below 0.05. The intervals are pointwise 95% intervals using text-group clustered uncertainty. The revision follows earlier exploration, so the tests are transparent reanalysis rather than prospective preregistration.

| Question and contrast | Adjusted difference | Pointwise 95% interval | Holm p | Interpretation |
|---|---:|---:|---:|---|
| RQ1, 10% more area | +10.26% | +9.68 to +10.83% | <.001 | Clear positive association |
| RQ1, additional bedroom | −6.89% | −8.92 to −4.82% | <.001 | At fixed area and other controls |
| RQ1, additional bathroom | +7.81% | +5.16 to +10.53% | <.001 | Positive adjusted association |
| RQ1, furnished | −1.84% | −4.67 to +1.08% | .644 | Insufficient evidence of a difference |
| RQ1, semi-furnished | −9.30% | −12.04 to −6.47% | <.001 | Negative compared with unfurnished |
| RQ3, additional photo | +0.98% | +0.59 to +1.38% | <.001 | Positive conditional association |
| RQ2, furnished × Yeka | +0.89% | −5.48 to +7.68% | .796 | Insufficient regional evidence |
| RQ2, semi-furnished × Yeka | −3.21% | −10.25 to +4.39% | .796 | Insufficient regional evidence |

**RQ1.** A three-bedroom unit of a fixed area may allocate less room per bedroom than a two-bedroom unit. This is one possible interpretation of the negative bedroom coefficient. The model cannot determine what would happen if the owner physically added a wall. The semi-furnished result can reflect differences in building stage or seller terminology. Furnishing labels are reported by advertisers.

**RQ2.** A nominal difference in two estimated premiums is not enough to establish a region interaction. The relevant interactions both have intervals spanning zero. The intervals also allow nontrivial differences, especially for semi-furnished apartments. Failure to reject is insufficient evidence of exact equality.

**RQ3.** More photos may accompany professional marketing or better properties. The lister control captures some observable differences in advertising but cannot remove all confounding. Separate estimates associate five extra photographs with approximately 4.9% higher asking prices in Bole and 5.4% in Yeka. These are conditional comparisons across advertisements.

The unrounded results are in [hypotheses.csv](results/hypotheses.csv). The notebook retains the exploratory regional coefficient comparisons and the with-and-without-lister analysis so that the primary family remains distinguishable from other comparisons.

### 6.4 Why the regional indicator is retained

| Test | Revised result | What it asks |
|---|---:|---|
| Classical Chow F, all 15 restrictions | F = 5.353, p < .001 | Can both intercept and all slopes be shared? |
| HC3 Wald, all 15 restrictions | χ² = 84.941, p < .001 | Same joint question with robust covariance |
| HC3 Wald, 14 slopes only | χ² = 11.694, p = .631 | Can slopes be shared after allowing a level shift? |
| Group-clustered Wald, all terms | p < .001 | Is the joint difference robust to text grouping? |
| Group-clustered Wald, slopes only | p = .572 | Is there collective evidence of different slopes under grouping? |

The original analysis had already identified a distinction between a regional price level and regional slopes. The revision makes that distinction operational in the demo. The shared fit estimates a Yeka coefficient of approximately −0.12183. Exponentiation gives a conditional difference of −11.5%, with an HC3 interval of roughly −13.8% to −9.1%. This is the adjusted location comparison. Differences in the raw medians also include variation in the composition of the properties.

### 6.5 Influence, rank and resampling

The revised influence screen uses Cook's distance greater than 4/n as a diagnostic. A flagged advertisement is retained in the main analysis. A temporary refit asks whether the substantive interpretation depends on high-influence observations.

During verification, all remaining Yeka values of the construction indicator became identical in the screened subset. A regression including that constant column could not uniquely identify its coefficient. The diagnostic now checks variation, lists omitted constant terms and verifies that the reduced matrix has full column rank. The full regional regression still includes construction wording.

Two exploratory tests cross the conventional unadjusted 5% cutoff after the screen. Bole furnishing reaches p ≈ .048 and the Yeka bedroom term changes from p ≈ .081 to .011. This sensitivity is a reason to show both estimates in [influence.csv](results/influence.csv) and avoid declaring a result established by selectively discarding observations.

The grouped bootstrap resamples whole text groups within each region 500 times. When a feature has no variation in a draw, its estimate is marked unavailable. The construction coefficient is estimable in 497 Bole draws and only 431 Yeka draws. The Yeka penthouse/duplex log-coefficient interval runs from approximately −.011 to +.213. Even though all four observed Yeka penthouses happen to be covered by the band, four cases cannot demonstrate reliable performance on luxury apartments.

The pooled five-fold photo coefficient stays positive, ranging from approximately .00846 to .01132. The log-area slope ranges from 1.009 to 1.057. The regional shift remains negative. These checks examine sensitivity to training composition. Five partially overlapping fits are not five independent experiments.

## 7. Prediction evaluation

The [validation guide](VALIDATION.md) documents the five evaluation practices, the two new isolation tests and the saved fold assignments. Use [development scores](results/development_comparison.csv) for model decisions. Sections 7.2 and 7.3 describe the later rotation across all 2,004 ads.

### 7.1 How folds are made

Random train-test splitting can place related advertisements on both sides of an evaluation. [Roberts and colleagues on structured cross-validation](https://hero.epa.gov/reference/5064786/) discuss why dependence matters for validation. Here, similar description groups provide a feasible blocking variable. They do not supply geographic or seller identities.

A five-fold stratified group split uses regional labels to balance the folds and seed 42 for repeatability. An assertion verifies that the training and evaluation IDs for text groups do not intersect. Every row receives one held-out prediction. The fold assignment is stored beside the listing ID, enabling independent inspection.

The first outer fold contains 321 Bole and 80 Yeka observations. The development comparison runs on the remaining 1,603 advertisements. Its mean log R² for pooled versus separate regressions is .712 versus .711 in Bole and .737 versus .724 in Yeka. The pooled equation then scores .718 and .739 on the reserved fold, with MAEs of 4.17M and 2.66M ETB respectively.

The holdout is internal. The original project had already explored the December source. The subsequent rotating five-fold summary uses all rows again. This does not create an independent external replication. Its purpose is to separate the revised development comparison from one check on a withheld partition.

### 7.2 Alternatives on common partitions

| Model | Bole log R² | Yeka log R² | Bole MAE, M ETB | Yeka MAE, M ETB |
|---|---:|---:|---:|---:|
| Regional median | −.006 | −.014 | 7.623 | 5.572 |
| Log area and region | .661 | .715 | 4.652 | 3.037 |
| Area, rooms and region | .668 | .714 | 4.586 | 3.024 |
| Shared slopes, no photos | .709 | .752 | 4.251 | 2.819 |
| Separate regional equations | .709 | .741 | 4.242 | 2.897 |
| Shared slopes and region | .712 | .757 | 4.224 | 2.787 |
| Standardised ridge | .712 | .758 | 4.228 | 2.783 |
| Quadratic and interaction terms | .711 | .758 | 4.287 | 2.806 |
| Random forest | .711 | .728 | 4.196 | 2.882 |
| Gradient boosting | .711 | .749 | 4.245 | 2.884 |
| Shared equation, random rows | .717 | .750 | 4.184 | 2.803 |

The median comparator predicts each region's training median on the log scale. The area baseline uses region and log area. The structural model adds bedrooms and bathrooms. The curved model adds squares of log area, the two room counts and photo count, plus log area interacted with furnished status. Ridge standardises within each training fold and uses a fixed penalty of 10. The forest uses 100 trees and a minimum of five observations per leaf. Gradient boosting uses depth-two trees. These are fixed benchmarks. No extensive hyperparameter search was conducted.

The random-row diagnostic moves in opposite directions across regions. Grouping slightly lowers Bole log R² but raises Yeka's in these partitions. This is evidence against assuming that eliminating a possible leak must reduce every observed score. The grouped design is preferred because the separation better matches the research question.

The shared specification performs slightly better than separate equations in both regions. Ridge is marginally ahead on Yeka log R² and the forest has lower Bole MAE. There is no single winner on every metric. The shared regression is retained because it gives an interpretable common equation, permits regional price-level adjustment and performs competitively. The grouped fold standard deviations of log R², .038 and .072, put small point differences in perspective.

### 7.3 Training gaps and errors in familiar units

| Fold-mean measurement | Bole | Yeka |
|---|---:|---:|
| Training log R² | .723 | .763 |
| Validation log R² | .712 | .757 |
| Validation original-price R² | .700 | .766 |
| Log RMSE | .257 | .222 |
| ETB RMSE | 6.53M | 3.91M |
| ETB MAE | 4.22M | 2.79M |
| Median absolute error | 2.89M | 1.97M |
| Median absolute percentage error | 16.18% | 13.57% |
| Within 10% of asking price | 33.5% | 40.1% |
| Within 20% | 58.6% | 67.2% |
| Within 30% | 77.6% | 85.2% |

The training and validation scores are computed within the same folds. Their differences are about .011 and .005. A small gap is reassuring for this sample, yet says little about completely different populations or future periods.

The mean of five fold medians can differ from the median of all held-out errors. Likewise, averaging fold R² values gives a different quantity from recomputing R² after concatenating predictions. [model_performance.csv](results/model_performance.csv) reports the arithmetic mean of per-fold metrics. [coverage.csv](results/coverage.csv) calculates subgroup metrics after assembling all held-out estimates. The React summary uses the former for R² and median percentage error and the latter for observed coverage.

For example, the average Bole absolute error is about 4.22M ETB while the average fold median is 2.89M. A few large differences pull the mean upward. Calling .712 an accuracy percentage would conceal this distribution and confuse explained log variation with successful price guesses.

## 8. Prediction bands and unusual prices

### 8.1 Why a single standard deviation was insufficient

The earlier interface used the same log-error multiplier for all apartments in a region. That produces a common proportional width. If errors are larger for expensive properties, overall coverage can look acceptable even while coverage at the top of the market is poor. HC3 standard errors on slopes do not change the prediction errors used for such a band.

There were also two range definitions. A model-based observation interval in the calculator and a residual screen in the application answered different questions. Notebook 04 and the demonstration now use the same empirical construction. This is an estimated comparison band with an 80% target. It is distinct from a 95% interval on a regression coefficient.

### 8.2 Calibration without use of outer test prices

For each of the five outer partitions the procedure is as follows.

1. Reserve the test groups. Fit the pooled regression using only the remaining rows.
2. Inside that training subset, split the groups five ways again. Predict each training observation from the other inner folds.
3. For each region, compute the one-third and two-thirds quantiles of those inner predictions in log units. No test asking price is used to decide its tier.
4. Calculate absolute differences between inner held-out log asking prices and predicted logs. In each region and tier take the 80th percentile using the higher observed order statistic. Separately record the regional sample standard deviation of signed errors for the extreme-gap screen.
5. Assign an outer observation to a tier using its prediction. If its fitted log is p and the selected width is w, the comparison range is exp(p − w) through exp(p + w). This makes the band symmetric in logs and asymmetric in ETB.
6. Compare the observed amount with the range only after constructing it. Record the ID, group, fold, tier, estimate, bounds, standardised gap, coverage and comparison category. Repeat until every listing has one outer prediction.
7. For the demonstration fit the coefficients on the complete sample and calibrate the displayed widths from grouped out-of-fold residuals on that sample. A listing used as a preset can therefore have a different estimate from its held-out audit row.

This procedure assesses the effect of estimated widths without directly calibrating on the outer test outcomes. It does not give distribution-free conditional coverage guarantees. Boundaries between price thirds can create small discontinuities in the displayed range even when the fitted amount changes smoothly.

### 8.3 Observed coverage

Both methods in this table use the same revised predictions and partitions. The comparator uses 1.28155 times the inner regional standard deviation. Results from the old trial's different sample should not be subtracted from these numbers as if only calibration changed.

| Region | Predicted tier | n | Fixed width | Empirical tier width |
|---|---|---:|---:|---:|
| Bole | Lower | 538 | 83.1% | 80.3% |
| Bole | Middle | 531 | 83.1% | 79.7% |
| Bole | Upper | 536 | 76.7% | 79.7% |
| Yeka | Lower | 135 | 79.3% | 78.5% |
| Yeka | Middle | 132 | 89.4% | 79.5% |
| Yeka | Upper | 132 | 76.5% | 81.8% |
| Bole | Overall | 1,605 | 80.9% | 79.9% |
| Yeka | Overall | 399 | 81.7% | 79.9% |

The empirical method brings the middle and upper tiers closer to the target, especially in Yeka. The lower Yeka tier moves slightly farther away. Semi-furnished Yeka listings have 76.1% coverage. Bole duplexes have 73.7% coverage across just 19 rows. This is why the interface presents regional coverage as an observed summary rather than promising that every type of apartment has the same uncertainty.

### 8.4 What the flags mean

| Region | Within | Below | Above | Large gap |
|---|---:|---:|---:|---:|
| Bole | 1,282 | 149 | 165 | 9 |
| Yeka | 319 | 40 | 36 | 4 |

A large gap means that the absolute log difference exceeds three regional error standard deviations. This heuristic takes priority over the above and below labels for in-scope observations. It is a screen for investigation. None of the 13 large gaps has a verified cause in the study. A seller's mistake, an unusually good or poor unit, an omitted street-level difference and an incomplete advertisement are all possible explanations. Without adjudication, precision and recall for identifying real pricing errors are unavailable.

## 9. React demonstration

### 9.1 A worked example

Consider a furnished Bole apartment advertised by an agent for 22,000,000 ETB, with 150 m², three bedrooms, two bathrooms, eight photos and all extra description boxes clear.

| Output | Bole | Same inputs in Yeka |
|---|---:|---:|
| Fitted asking price | 21.01M ETB | 18.60M ETB |
| Lower empirical endpoint | 15.55M ETB | 13.74M ETB |
| Upper empirical endpoint | 28.37M ETB | 25.17M ETB |
| Comparison | Within | Within |
| Coarse support count | 385 | 68 |

The Bole amount is roughly 4.7% above the fitted estimate and inside the band. Changing the region changes the fitted level by about −11.47%. The support count also changes because the two samples have different sizes. Neither count means that hundreds of apartments are otherwise identical to this one.

An increase from eight to thirteen photos changes the estimate by approximately 5.01%. The comparison exponentiates five times the fitted photo slope. It answers how the equation responds to a different input. It cannot show that uploading pictures would increase the sale price.

### 9.2 Guardrails now applied

- The form uses the observed regional range. Bole supports 31–500 m², one to six bedrooms, one to six bathrooms and 5–20 photographs. Yeka supports 32–528 m², one to six bedrooms, one to five bathrooms and 5–21 photographs.
- Whole-number checks apply to room counts and photographs. Area can be fractional. Price must be finite and positive. Invalid categories or unsupported combinations cannot produce a normal comparison.
- The 15–150 m² per bedroom and bathrooms-at-most-bedrooms-plus-two restrictions come from the same exported rules as the cleaner. A 40 m² six-bedroom apartment fails the first check. A one-bedroom apartment with four bathrooms fails the second.
- Each hypothetical change is validated after applying the change. A Yeka comparison is omitted if the Bole inputs exceed Yeka's limits. Example buttons derive from the fitted sample. The initial form is reset on loading instead of trusting previously saved values from another schema.
- A supplied amount beyond the total or per-m² price limits receives an out-of-scope message. The fitted reference remains visible for illustration. The interface does not classify that amount as a bargain or an ordinary high offer.
- A support count uses the combination of region, bedroom count, ordinary versus penthouse/duplex and the integer part of floor area divided by 50. For example, 150 belongs to the interval starting at 150 and ending before 200. A warning appears below ten observations. The threshold is a communication choice. This count cannot measure full multivariate support or model confidence.
- The screen uses a linear ETB axis. The thin mark shows the fitted price, the heavier pin shows the entered amount and shading identifies the empirical interval. The numeric display remains available without colour interpretation.
- Each photo, furnishing or structural comparison changes one input with the others fixed. Language in the description is treated as recorded wording. A title-deed checkbox never confirms ownership.
- The summary identifies log-price R² and the mean of fold-specific median absolute percentage errors. The period and model version are visible. No live property prices are requested.

### 9.3 Export contract

The JSON specifies the period, version, method, seed, dependency versions, fingerprints, joint screening limits, named coefficients, tier cutpoints, error widths, residual scales, sample counts, category examples and regional bounds. The app uses coefficient names rather than relying on a positional feature array. Python tests also compare the exported ordering and coefficients against a fresh design matrix.

The sync script requires the source JSON. It no longer continues with a potentially stale local copy when the source is absent. The test, development and production build commands refresh the copy. The full JSON contains a small number of structured examples and aggregated support counts. Free text, seller details, source URLs and raw listing identifiers are excluded from the demo export.

## 10. Reproducibility and data handling

### 10.1 Notebook execution

The first two notebooks contained working changes before this revision. Local reference copies of the four input notebooks were retained in the ignored private directory. The revised notebooks use a fresh kernel per stage. The runner resolves the current Python executable and starts the notebooks from the project root. It writes each notebook after successful execution. Intermediate CSV writes occur during computation, so rerun the affected stage and its downstream stages if a run is interrupted.

The blanket warning suppression was removed. That exposed the rank issue described in section 6.5. The saved executions have sequential counts, no error outputs and no cell-level warning streams. Local Jupyter startup can still emit platform-specific transport notices outside notebook outputs.

The project description and package command now identify and run the study. SciPy and nbclient are explicit dependencies. The lockfile was refreshed. Python 3.14 is the tested project environment. No claim is made that the statistical method needs this particular Python version or that older environments were tested.

### 10.2 Acquisition and preservation

The study does not invoke network collection. The optional scripts write independent timestamped runs beneath the ignored private directory. The December source is preserved. Within a new collection, the latest observation of a repeated ID replaces its earlier copy for that run. A later independent run has its own file. This avoids treating an existing historical record as a permanent reason to skip an ID.

The collection helper limits retries, checks response structure, detects identical repeated pages, records page and bracket outcomes, periodically writes a temporary file and replaces the checkpoint after the write. Incomplete brackets produce a visible failure after the remaining work. A successfully reached empty page is distinguished from an invalid response. This is operational bookkeeping. It cannot prove that the platform exposed every eligible property.

The optional photo helper reads counts for the matching listing ID and writes its cache through a temporary file. The supplied counts are used directly in reproduction. No new scrape or new source history was created as part of testing.

### 10.3 Privacy

The raw snapshot is unchanged. The primary mask operates on listing title, description and URL. The supplementary audit applies a distinct pattern for candidate phone numbers and an email-like pattern. It reports counts without reproducing contact details. In this snapshot both checks reported zero matches in all three fields. These patterns can miss unusual representations, names, messaging handles or indirect personal information.

All analysis extracts now omit free text and listing URLs. The remaining identifiers are linkable to source records. The derived tables are therefore pseudonymous at best. Public redistribution requires a separate review of permissions and privacy. No files were published or sent to third parties.

## 11. Verification and evidence

| Check | What was exercised | Evidence |
|---|---|---|
| Notebook sequence | Rebuild, EDA, regression, calibration, export | Four saved executed notebooks |
| Data integrity | Exact equality of extracts, ranges, IDs and model input exclusions | [Python tests](test_study.py) |
| Identity | Conflicting bathrooms, matching full text, short text | Synthetic repeat fixture |
| Selection and parsing | Apartment, studio and villa, m² fallback, storage and installment wording | Synthetic eligibility fixture |
| Collection | Redaction, matching photo ID, malformed and empty page response | Offline fixtures and mocks |
| Group isolation | No group crosses outer folds, every ID appears once, interval membership matches bounds | Python fold test and listing flags |
| Model consistency | Refit coefficients, file fingerprints, statsmodels prediction comparison on all rows | Python tests and notebook 04 |
| Frontend arithmetic | All 24 region, furnishing and advertiser examples, scenario filtering and extreme-gap checks | [JavaScript tests](app/pricing.test.js) |
| Initial interface | Complete React render with the study period, correct population and finite estimate | [Render test](app/render.test.js) |
| Static bundle | Production Vite compilation and model sync | npm run build |

The updated verification run passed nine Python tests and four JavaScript tests. Two new Python tests check the saved development split and verify that changing the holdout prices leaves the fitted slopes and training MAE unchanged. The React render test uses server-side rendering. It does not measure real users' comprehension, mobile usability or the effectiveness of the labels in a negotiation. Live scraping was deliberately excluded. Input fingerprints are for provenance and repeatability. They do not independently certify the truth of the source.

## 12. What remains outside the evidence

1. **Time generalisation.** December is the only observed period. Any assessment of a later market requires later data. That study is deferred.
2. **Verified property identity.** Similar descriptions are a proxy. Building IDs, seller identifiers collected with appropriate permissions or independent property matching could improve grouping.
3. **Independent language review.** The small AI-reviewed set exposes errors and makes them reproducible. Representative bilingual human annotation, with disagreements reconciled, would be needed for credible population precision and recall.
4. **Transactions and expert judgments.** The model cannot establish actual sale prices or the correctness of extreme-price labels. Independent outcomes would be required to evaluate either task.
5. **Sparsity and omitted quality.** Rare unit types and construction wording remain uncertain. Exact neighbourhood, view, building age, physical condition and finishing quality cannot be recovered reliably from this snapshot.
6. **Application impact.** The React app demonstrates the equation. No claim is made that it improves purchase decisions. A separate usability or decision study would be required for that conclusion.

The defensible conclusion is that recorded apartment features and location explain a substantial share of the variation in December log asking prices. A shared-slope regional equation is competitive under grouped internal validation. The conditional photo association is positive but contributes modestly to prediction. The data support a difference in adjusted regional price levels more clearly than different furnishing associations.

