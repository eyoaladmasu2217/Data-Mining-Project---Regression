import model from "./pricing_model.json";

export const PRESETS = model.examples
  .filter(p => p.lister_type === "Agent" && p.furnishing !== "Semi-Furnished")
  .map(p => ({ ...p, label: [p.region, p.area_sqm + " m²", (p.price / 1e6).toFixed(1) + "M"].join(" · ") }));
export const DEFAULT_FORM = PRESETS[0];
