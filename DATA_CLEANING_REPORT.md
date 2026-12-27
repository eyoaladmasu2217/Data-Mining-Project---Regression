# Data cleaning and preprocessing

## Why cleaning matters for the research questions

A 150 m² apartment listed for 3 million ETB implies 20,000 ETB per m². The total alone passes the study's lower bound, while the implied unit price falls below it. Perhaps the seller quoted a deposit, or perhaps the offer is genuine. The rule puts it outside the population studied here. It cannot establish which explanation is true.

| Research question | How a data problem could change the answer | What the pipeline does |
|---|---|---|
| RQ1 · Area, rooms and furnishing | A development advertises several layouts in one description | Prefer the structured size, check room consistency and document the first-match fallback |
| RQ2 · Regional furnishing differences | Similar units in a block share area and price, so a broad duplicate key can erase distinct ads | Require stronger description evidence and retain separate regional counts at every step |
| RQ3 · Photographs | Treating an uncollected count as zero creates artificial short galleries | Join by ad ID and compare models with and without photos on the same rows |

## How the cleaning process evolved

The first trial raised three questions that shape the current workflow.

1. **Which export should the analysis trust?** Separate cleaning paths could produce different samples. The notebook and command line now use the same builder. Regional files are derived from the combined table, which makes it possible to reconcile each ID.
2. **How much evidence justifies deleting an ad?** A broad four-field key would leave 1,967 linked observations. The current rule keeps 2,004. The difference of 37 shows how much the choice matters even when the prediction scores barely move. Similar descriptions still travel together during validation.
3. **Who is missing from the photo analysis?** Of 2,103 eligible Bole ads, 498 lack a usable link. In Yeka, 89 of 488 do. The loss rates are about 23.7% and 18.2%. Gallery availability changes the regional mix before any regression is fitted.

The [revision history and sensitivity analysis](IMPROVEMENTS_DONE_AFTER_THE_1ST_TRIAL.md) explain how these decisions affected the estimates. The ledger below follows the current implementation.

## Scope and provenance

This study covers apartments advertised for sale in Bole and Yeka in December 2026. The source is a single Jiji Ethiopia snapshot. The study period comes from the project provenance. A date cannot be independently inferred for every advertisement. No later observations enter any calculation.

The national source is `jiji_ethiopia_all_24k.csv`. The name is historical. Its actual row count is 22,968. The supplied `photo_counts_cache.csv` contains listing-page counts keyed by advertisement ID. The original inputs are preserved. [Notebook 01](01_data_cleaning_preprocessing.ipynb) calls [the shared cleaner](cleaned_and_audited.py). All later notebooks consume `model_ready_bole_yeka.csv`.

## Study scope and the reasons behind it

**What should one row represent?** An advertisement for the purchase of one residential apartment unit in Bole or Yeka, with an asking amount in Ethiopian birr. A monthly rental, a plot of land and a whole building can all carry an ETB figure. They answer different economic questions. We define the comparison before fitting a regression so that a change in a coefficient has a consistent interpretation.

### Why Bole and Yeka?

The original advisor guidance was to study two sub-cities separately so we could compare the relationship between price and apartment characteristics in each. A single citywide location adjustment would allow different price levels while assuming the same furnishing difference everywhere. RQ2 specifically asks whether that assumption holds.

We chose the two most common region labels in the national file. This choice uses listing volume before looking at the fitted prices. The next largest label, Akaky Kaliti, has 1,418 ads across all categories. Even the second-largest group, Yeka, falls from 4,006 raw ads to 399 complete observations after screening. Starting with larger groups leaves more observations for comparisons within each furnishing category.

| Region | All raw ads | Sale or new-build categories | Eligible before requiring photos | Final linked ads |
|---|---:|---:|---:|---:|
| Bole | 12,499 | 7,143 | 2,103 | 1,605 |
| Yeka | 4,006 | 2,311 | 488 | 399 |
| Combined | 16,505 | 9,454 | 2,591 | 2,004 |

Together the two labels account for about 71.9% of the 22,968 raw ads. This measures coverage on Jiji in the supplied snapshot. We cannot infer their share of Addis Ababa's housing stock, sales or population. Neither sub-city stands in for the rest of the city. We retain all eligible Yeka ads and report uncertainty separately because the smaller group gives less information about uncommon features.

**How the revised model follows that guidance.** Notebook 03 fits separate equations for research, tests region-by-furnishing interactions directly and compares predictive accuracy with a shared equation. The demonstration uses shared slopes and a Yeka indicator because that specification performed well on held-out groups. The choice of prediction equation does not remove the regional research comparison.

### Why sales, and why keep new builds?

The response is the seller's advertised total purchase price. Consider an illustrative 150 m² unit offered for 60,000 ETB per month or 18 million ETB to buy. Both records describe the same size and rooms. Treating the two amounts as purchase prices would create a 300-fold discrepancy. Multiplying rent by twelve would give annual rent, which still measures a different quantity. When an ad offers both options and states one amount, we cannot reliably assign that amount to a transaction.

The two-region category breakdown explains exactly where the first large reduction occurs.

| Raw category | Ads | Decision and reason |
|---|---:|---|
| Houses & Apartments for Sale | 9,220 | Keep for title screening because houses and apartments share a category |
| New Builds | 234 | Keep as candidates because a developer can advertise individual apartments here |
| Houses & Apartments for Rent | 4,996 | Exclude recurring housing payments |
| Commercial Property for Rent | 1,434 | Exclude business premises and rental amounts |
| Land & Plots for Sale | 604 | Exclude land purchases because plot size and indoor floor area measure different things |
| Land & Plots for Rent | 17 | Exclude leased land for both reasons |
| **Total** | **16,505** | **9,454 proceed and 7,051 leave at this step** |

A new-build listing can quote an installment or deposit. We retain candidates so the analysis can include developer offers, then check explicit total amounts and price bounds. Construction and payment wording enter separately because a finished unit can offer installments and an unfinished unit can require full payment. These checks cannot verify every advertised total.

### Why restrict the comparison to apartment units?

For apartments we can compare indoor floor area, bedrooms, bathrooms and furnishing using a common set of measurements. A detached house may include a plot, garden, service quarters or redevelopment potential. A whole building may contain several independently rentable units. An office may derive much of its value from business access. A bedroom coefficient would be hard to interpret across those offers.

- **Penthouses and duplexes** can be individual apartment units. We keep them when they pass the other screens. Only 37 Bole and 10 Yeka ads in the final data belong to these two types combined, so one indicator captures their difference from ordinary units. We cannot reliably distinguish every subtype by region.
- **Studios** can be legitimate homes with no separate bedroom. The study requires at least one bedroom and checks floor area per bedroom. Coding a studio as one bedroom would invent a room, while dividing by zero would make the check undefined. A studio study would need a different layout measure.
- **Condominium schemes** such as 20/80 and 40/60 can involve different financing and allocation arrangements. The project treats those offers as a separate segment. The text rule allows some landmarks and price comparisons, but it can still misclassify a private apartment. It identifies wording, never the verified legal status of a unit.
- **Date and source** stay fixed at the supplied December 2026 Jiji snapshot. This keeps the analysis within one collection period. The raw fields do not establish a posting date for every ad. We cannot estimate time trends or realised sale prices from this source.

### Scope table · What leaves at each step?

Read down the table. “Removed” counts only newly excluded ads. The regional columns show what remains after each decision. At the national starting point they are subsets of the total.

| Step | Rule and reason | Removed | Remaining | Bole | Yeka |
|---|---|---:|---:|---:|---:|
| Start | National property listings across all categories | — | 22,968 | 12,499 | 4,006 |
| 2.1 | Keep the two largest regional samples for the planned comparison | 6,463 | 16,505 | 12,499 | 4,006 |
| 2.2 | Keep sale and new-build categories to isolate potential purchases | 7,051 | 9,454 | 7,143 | 2,311 |
| 2.3 | Remove rental and mixed sale/rent wording because the amount is ambiguous | 33 | 9,421 | 7,119 | 2,302 |
| 2.4 | Remove explicit commercial offers because business premises have different uses | 1 | 9,420 | 7,118 | 2,302 |
| 2.5 | Require an apartment, penthouse or duplex title to isolate unit-level offers | 6,490 | 2,930 | 2,345 | 585 |
| 2.6 | Exclude studio titles to preserve a meaningful bedroom denominator | 10 | 2,920 | 2,337 | 583 |

**How the title and description work together.** The raw file has no dedicated property-type column. For a title like *Furnished 3bdrm Apartment in Ayat, Yeka for sale*, the parser skips the furnishing and bedroom prefixes and reads *Apartment* before the first “ in ”. A missing or unfamiliar title format can therefore exclude a genuine unit.

The earlier keyword approach could discard a flat advertised in a G+12 building or a gated compound. The revised procedure checks the title first, then looks for contradictions in the description. “Shop for sale” is commercial evidence. “Near a shop” alone is insufficient. Likewise, “per month”, “ለኪራይ” and “sale/rent” can disqualify a sale-category ad. This is why only one row leaves at the explicit commercial screen, while thousands leave at the unit-title screen.

**Checkpoint.** The remaining 2,920 ads fit the initial scope. We still need to determine whether their measurements are usable, whether the price describes the whole unit, whether another ad repeats the offer and whether photo evidence is available.

### From 2,920 candidates to 2,004 complete rows

The thresholds below are study choices. They help catch entry mistakes, but an unusual genuine home can fail a screen. A row outside our scope can still be a valid advertisement.

| Decision | Why apply it here? | Removed | Remaining | Bole | Yeka |
|---|---|---:|---:|---:|---:|
| Require price, area, bedrooms, bathrooms and furnishing | Missing values prevent the core comparisons. Filling them with typical values would change the observed relationships | 34 | 2,886 | 2,312 | 574 |
| Positive price and 25–600 m² | Logs require positive inputs. Very small entries can be placeholders and very large areas may describe plots | 35 | 2,851 | 2,289 | 562 |
| 1–6 bedrooms and 1 to bedrooms + 2 bathrooms | Screen possible building totals and swapped counts while allowing extra bathrooms | 62 | 2,789 | 2,241 | 548 |
| 15–150 m² per bedroom | A 60 m² five-bedroom ad passes the individual limits but gives just 12 m² per bedroom | 6 | 2,783 | 2,236 | 547 |
| Check explicit text totals | A field of 6M against a stated total of 20M differs by 70%. Exclude gaps over 20% rather than guessing which amount to use | 3 | 2,780 | 2,234 | 546 |
| Check for houses and villas | Low-rise or villa wording without corroborating apartment language can indicate a whole house despite the title | 46 | 2,734 | 2,213 | 521 |
| Check condominium wording | Screen scheme references and allow recognised comparisons and landmarks | 50 | 2,684 | 2,170 | 514 |
| Require 1.5–500M ETB and 40,000–350,000 ETB/m² | Catch possible deposits, placeholders or extra zeros while checking the amount against size | 78 | 2,606 | 2,115 | 491 |
| Remove high-confidence repeats | Repeated ads would give one offer extra weight in least squares | 15 | 2,591 | 2,103 | 488 |
| Require a successful listing-page count | Missing evidence cannot tell us how many photos the ad displayed | 587 | 2,004 | 1,605 | 399 |

**How to interpret the thresholds.** The 20% tolerance allows rounding and approximate wording. It only applies when the description contains a recognised total in millions. A missing text total supplies no cross-check. We do not convert a down payment into a guessed asking price. Similarly, the area-per-bedroom ratio divides the entire unit by bedroom count. It does not measure bedroom floor space.

**Why use fixed limits?** Squared errors give large misses considerable influence. Trimming a fixed percentage of the most expensive homes would always remove some of them, even if all their amounts were plausible. Explicit limits let us explain each exclusion and repeat the analysis under different limits. They still select on the response. In [the sensitivity analysis](results/sensitivity.csv) a narrower price window removes 34 linked observations and improves both regions' scores. We keep the original window because the narrower one changes the question by removing harder cases.

See [the full ledger](results/funnel.csv) for the exact labels used by the cleaner.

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

## What leakage checks can and cannot prevent

**Outcome leakage.** The regression receives neither the asking amount nor the derived per-m² price as an input. The outcome still determines eligibility through price limits. The [alternative screens](results/sensitivity.csv) help assess that selection. They cannot tell us how the model would behave on all excluded offers.

**Related advertisements.** The same development can appear more than once. Grouping by description before assigning folds reduces the chance that a near-copy teaches the model the answer to a test case. Two agents can still describe the same home in different words.

**Prediction ranges.** Notebook 04 sets widths using errors from inner training partitions. Held-out asking amounts enter the final coverage calculation only after the comparison ranges have been assigned.

## Reproduce and reconcile the files

From the project root, run `uv run --locked python run_study.py 01` to refresh the cleaning notebook and extracts. Use `uv run --locked python run_study.py` when the downstream results also need refreshing.

1. Follow [the ledger](results/funnel.csv) through the last two rows. The wider population should contain 2,591 ads and the linked population 2,004.
2. Compare the regional IDs with the corresponding rows in the combined file. There should be 1,605 Bole and 399 Yeka observations.
3. For a disputed repeat, trace the ID in [the identity audit](results/duplicates.csv). Several retained IDs can share a validation group.
4. Check that every model row has a photo count. A missing link belongs in the wider comparison only.

## Verification

Run `python -m unittest -v` after the four notebooks. The checks reconcile regional files, assert group isolation, verify exported coefficients and source fingerprints, test the identity criteria and exercise the listing-page parser on a local fixture. [The revision report](IMPROVEMENTS_DONE_AFTER_THE_1ST_TRIAL.md) explains the statistical implications and the remaining limits.
