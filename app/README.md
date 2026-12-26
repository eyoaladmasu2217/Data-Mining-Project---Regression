# December 2026 regression demonstration

This React interface visualises the pooled log-price model in notebook 04. It compares an asking amount with a fitted geometric estimate. It cannot establish market value or a sale price.

From this folder with Node.js 18 or later and npm, run `npm ci`, `npm test` and `npm run dev`. Open the local address printed by Vite. Use `npm run build` for the static bundle. The development and build commands copy the current results/pricing_model.json and stop if it is absent. Restart after rerunning notebook 04.

1. Select Bole or Yeka and supply floor area, rooms, furnishing, photo count and advertiser type. Use the checkboxes for wording in the advertisement. Select the penthouse/duplex box for that unit category.
2. The form applies observed regional bounds and the study's joint room rules. Asking prices outside the study limits receive an out-of-scope message. The support count uses region, bedrooms, unit category and a 50 m² area bin. Fewer than ten examples triggers a caution. Similarity on other dimensions is unknown.
3. The estimate equals exp(Xβ). The shaded band uses an empirical log-error width specific to the region and fitted price third. The pin is the supplied amount. A gap exceeding three regional error standard deviations receives a separate review message.
4. Each comparison changes one input and recomputes the fitted amount. These are statistical associations. Exact location, quality, floor and legal status remain unverified.

The four examples are drawn from the full fit. Held-out estimates for the same ads can differ. The test suite compares all 24 exported category examples to Python and checks validation and boundary behaviour. Everything is computed locally. The application is a course illustration with a fixed study period.
