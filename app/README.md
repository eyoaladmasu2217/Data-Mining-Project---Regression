# December 2026 regression demonstration

This React interface visualises the pooled log-price model in notebook 04. It compares an asking amount with a fitted geometric estimate. It cannot establish market value or a sale price.

## Start the app

From this folder with Node.js 18 or later and npm, run `npm ci`, `npm test` and `npm run dev`. Open the local address printed by Vite. Use `npm run build` for the static bundle. The development and build commands copy the current results/pricing_model.json and stop if it is absent. Restart after rerunning notebook 04.

## Read the comparison

1. Select Bole or Yeka and supply floor area, rooms, furnishing, photo count and advertiser type. Use the checkboxes for wording in the advertisement. Select the penthouse/duplex box for that unit category.
2. The form applies observed regional bounds and the study's joint room rules. Asking prices outside the study limits receive an out-of-scope message. The support count uses region, bedrooms, unit category and a 50 m² area bin. Fewer than ten examples triggers a caution. Similarity on other dimensions is unknown.
3. The estimate equals exp(Xβ). The shaded band uses an empirical log-error width specific to the region and fitted price third. The pin is the supplied amount. A gap exceeding three regional error standard deviations receives a separate review message.
4. Each comparison changes one input and recomputes the fitted amount. These are statistical associations. Exact location, quality, floor and legal status remain unverified.

The four examples are drawn from the full fit. Held-out estimates for the same ads can differ. The test suite compares all 24 exported category examples to Python and checks validation and boundary behaviour. Everything is computed locally. The application is a course illustration with a fixed study period.

## A worked example

Choose an ordinary furnished apartment in Bole advertised by an agent. Enter 150 m², three bedrooms, two bathrooms, eight photos and an asking price of 22 million ETB. Clear the wording boxes.

| Readout | Bole | Change only the region to Yeka |
|---|---:|---:|
| Fitted amount | 21.01M ETB | 18.60M ETB |
| Comparison range | 15.55M–28.37M | 13.74M–25.17M |
| Examples in the support group | 385 | 68 |

Both comparisons fall inside the range. The regional coefficient changes the fitted level. The range changes separately because the two regions have different error distributions. The support count drops because fewer Yeka ads meet the same coarse criteria.

Return to Bole and change the photo count from eight to thirteen. The estimate rises by about 5%. This demonstrates the fitted photo association from RQ3. The study never observed what happened when a seller added photographs to the same advertisement.

## Trace a result back to the study

- [Notebook 03](../03_regression_modelling.ipynb) explains why the app uses shared feature slopes and a regional adjustment.
- [Notebook 04](../04_platform_application.ipynb) checks the exported calculation against Python and evaluates the ranges.
- [The model export](../results/pricing_model.json) contains the parameters used by the interface. Restart the development server after refreshing it.
- [The listing audit](../results/listing_price_flags.csv) evaluates each ad without its description group in training. Use this file to evaluate accuracy. The interface uses all 2,004 ads for its fitted equation.
