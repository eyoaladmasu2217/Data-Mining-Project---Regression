// Shared-slope log-price regression. The export owns all numeric bounds.
export function validate(model, form) {
  const region = model.regions[form.region];
  if (!Object.hasOwn(model.regions, form.region)) return ["Choose Bole or Yeka"];
  const issues = [];
  const labels = { area_sqm: "Area (m²)", bedrooms: "Bedrooms", bathrooms: "Bathrooms", photo_count: "Photos" };
  for (const [key, [lo, hi]] of Object.entries(region.ranges)) {
    const v = Number(form[key]);
    if (!Number.isFinite(v) || v < lo || v > hi || (key !== "area_sqm" && !Number.isInteger(v))) {
      issues.push(labels[key] + " must be " + (key === "area_sqm" ? "" : "a whole number ") + "between " + lo + " and " + hi);
    }
  }
  const { area_per_room: [lo, hi], extra_baths } = model.rules;
  const area = form.area_sqm / form.bedrooms;
  if (area < lo || area > hi) issues.push("Allow " + lo + "–" + hi + " m² per bedroom");
  if (+form.bathrooms > +form.bedrooms + extra_baths) issues.push("Bathrooms may exceed bedrooms by at most " + extra_baths);
  if (!["Agent","Developer","Owner","Unknown"].includes(form.lister_type)) issues.push("Choose a lister type");
  if (!["Unfurnished","Semi-Furnished","Furnished"].includes(form.furnishing)) issues.push("Choose furnishing");
  return issues;
}

export function logPredict(model, f) {
  const x = {
    Intercept: 1, log_area: Math.log(f.area_sqm), bedrooms: +f.bedrooms, bathrooms: +f.bathrooms,
    is_furnished: f.furnishing === "Furnished", is_semi_furnished: f.furnishing === "Semi-Furnished",
    photo_count: +f.photo_count, mentions_payment: !!f.payment, mentions_offplan: !!f.offplan,
    is_penthouse_duplex: !!f.penthouse, has_title_deed: !!f.title_deed, mentions_amenity: !!f.amenity,
    Developer: f.lister_type === "Developer", Owner: f.lister_type === "Owner",
    Unknown: f.lister_type === "Unknown", Yeka: f.region === "Yeka",
  };
  return Object.entries(model.coefficients).reduce((s,[key,b]) => s + b * Number(x[key]), 0);
}

export function judge(model, f) {
  const price = Number(f.price);
  if (validate(model, f).length || !Number.isFinite(price) || price <= 0) return null;
  const r = model.regions[f.region];
  const y = logPredict(model, f);
  const width = r.widths[r.cuts.filter(c => y >= c).length];
  const gap = Math.log(price) - y;
  const z = gap / r.sd;
  const key = [+f.bedrooms, Number(!!f.penthouse), Math.floor(f.area_sqm / 50)].join("-");
  const inside = (x,[lo,hi]) => x >= lo && x <= hi;
  const outside = !inside(price,model.rules.price) || !inside(price/f.area_sqm,model.rules.unit_price);
  return {
    predicted: Math.exp(y), low: Math.exp(y-width), high: Math.exp(y+width),
    flag: outside ? "outside" : Math.abs(z) > model.check_z ? "check" : gap > width ? "high" : gap < -width ? "low" : "within",
    support: r.support[key] ?? 0,
  };
}

export function whatIf(model, f) {
  const base = logPredict(model, f);
  const other = f.region === "Bole" ? "Yeka" : "Bole";
  const changes = [
    ["10% more floor area", { area_sqm: f.area_sqm * 1.1 }],
    ["One more bathroom", { bathrooms: +f.bathrooms + 1 }],
    ["One more bedroom, same area", { bedrooms: +f.bedrooms + 1 }],
    ...["Unfurnished","Semi-Furnished","Furnished"].filter(v => v !== f.furnishing).map(v => [v, { furnishing:v }]),
    ["Five more photos", { photo_count: +f.photo_count + 5 }],
    ["Same details in " + other, { region:other }],
  ];
  return changes.flatMap(([label, patch]) => {
    const changed = { ...f, ...patch };
    if (validate(model, changed).length) return [];
    return [{ label, pct: Math.expm1(logPredict(model, changed) - base) * 100 }];
  });
}
