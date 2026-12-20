// Pure prediction logic: reproduces the statsmodels OLS models from notebook 04.
// The model JSON comes from results/pricing_model.json (copied by scripts/sync-model.mjs).

const FEATURES = [
  "bedrooms", "bathrooms", "is_furnished", "is_semi_furnished", "photo_count",
  "mentions_offplan", "is_penthouse_duplex", "has_title_deed", "mentions_amenity",
];

export const FURNISHING = {
  Unfurnished: { is_furnished: 0, is_semi_furnished: 0 },
  "Semi-Furnished": { is_furnished: 0, is_semi_furnished: 1 },
  Furnished: { is_furnished: 1, is_semi_furnished: 0 },
};

// Form values -> model inputs
export function toModelInput(form) {
  return {
    area_sqm: Number(form.area_sqm),
    bedrooms: Number(form.bedrooms),
    bathrooms: Number(form.bathrooms),
    ...FURNISHING[form.furnishing],
    photo_count: Number(form.photo_count),
    lister_type: form.lister_type,
    mentions_offplan: form.offplan ? 1 : 0,
    is_penthouse_duplex: form.penthouse ? 1 : 0,
    has_title_deed: form.title_deed ? 1 : 0,
    mentions_amenity: form.amenity ? 1 : 0,
  };
}

// Returns a list of problems; empty when the apartment is inside the training range
export function validate(model, input) {
  const labels = { area_sqm: "floor area", bedrooms: "bedrooms", bathrooms: "bathrooms", photo_count: "photos" };
  return Object.entries(labels)
    .filter(([key]) => {
      const [lo, hi] = model.valid_ranges[key];
      const v = input[key];
      return !(Number.isFinite(v) && v >= lo && v <= hi);
    })
    .map(([key, label]) => `${label} must be ${model.valid_ranges[key][0]}–${model.valid_ranges[key][1]}`);
}

// Predicted log(price) for one apartment in one region
export function logPredict(model, region, input) {
  const r = model.regions[region];
  const x = { Intercept: 1, log_area: Math.log(input.area_sqm) };
  for (const f of FEATURES) x[f] = Number(input[f]);
  return r.columns.reduce((sum, col) => {
    const value = col.startsWith("C(lister_type")
      ? (col.endsWith(`[T.${input.lister_type}]`) ? 1 : 0)
      : x[col];
    return sum + r.coefficients[col] * value;
  }, 0);
}

// Verdict for an asking price, using the same rule as the listing flags in notebook 04
export function judge(model, region, input, price) {
  const y = logPredict(model, region, input);
  const sd = model.regions[region].flag_residual_sd;
  const { fair_band_z: fz, check_z: cz } = model.flags;
  const z = (Math.log(price) - y) / sd;
  const flag = Math.abs(z) > cz ? "check" : z > fz ? "high" : z < -fz ? "low" : "fair";
  return {
    flag, z,
    predicted: Math.exp(y),
    fairLow: Math.exp(y - fz * sd), fairHigh: Math.exp(y + fz * sd),
    checkLow: Math.exp(y - cz * sd), checkHigh: Math.exp(y + cz * sd),
  };
}

// "What moves the price": % change in the typical price when one detail changes
export function whatIf(model, region, input) {
  const base = Math.exp(logPredict(model, region, input));
  const other = region === "Bole" ? "Yeka" : "Bole";
  const scenarios = [
    ["+10% floor area", { area_sqm: input.area_sqm * 1.1 }],
    ["+1 bathroom", { bathrooms: input.bathrooms + 1 }],
    ["+1 bedroom, same floor area", { bedrooms: input.bedrooms + 1 }],
    input.is_furnished
      ? ["Unfurnished instead", FURNISHING.Unfurnished]
      : ["Furnished instead", FURNISHING.Furnished],
    input.is_semi_furnished
      ? ["Unfurnished instead", FURNISHING.Unfurnished]
      : ["Semi-furnished instead", FURNISHING["Semi-Furnished"]],
    ["+5 photos", { photo_count: input.photo_count + 5 }],
    [input.mentions_offplan ? "Finished, not off-plan" : "Sold off-plan", { mentions_offplan: 1 - input.mentions_offplan }],
  ];
  const seen = new Set();
  const rows = [];
  for (const [label, change] of scenarios) {
    const changed = { ...input, ...change };
    if (seen.has(label) || validate(model, changed).length) continue;
    seen.add(label);
    rows.push({ label, pct: (Math.exp(logPredict(model, region, changed)) / base - 1) * 100 });
  }
  rows.push({ label: `Same apartment in ${other}`, pct: (Math.exp(logPredict(model, other, input)) / base - 1) * 100 });
  return rows;
}
