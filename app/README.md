# Apartment price checker

An interactive demo of the pricing model from `04_platform_application.ipynb`. Pick Bole or Yeka, enter an apartment's details and its asking price, and the app says whether the price looks **fair**, **priced high**, **a bargain** or **worth checking**.

## Run it

Requires [Node.js](https://nodejs.org) 18 or newer.

```bash
cd app
npm install      # first time only
npm run dev      # opens http://localhost:5173
```

`npm run build` creates a static site in `app/dist/` that can be hosted anywhere.

## Where the numbers come from

- `npm run dev` and `npm run build` first copy `results/pricing_model.json` (written by notebook 04) to `src/pricing_model.json`. After you refit the model and re-run notebook 04, restart `npm run dev` to pick up the new model.
- `src/pricing.js` reproduces the statsmodels OLS models exactly: predicted log(price) = intercept + Σ coefficient × feature, one model per sub-city.
- The verdict uses the same rule as the listing flags in notebook 04: z = (log(asking price) − predicted log price) ÷ the region's out-of-fold residual SD. |z| ≤ 1.28 is fair, beyond that priced high or low, and |z| > 3 is "check".
- Apartments outside the training range (25–600 m², 1–6 bedrooms, 1–6 bathrooms, 5–21 photos; the limits are `valid_ranges` in `results/pricing_model.json`) are refused instead of extrapolated.
- The example buttons (`src/presets.js`) are real listings from the data set, one per verdict.
