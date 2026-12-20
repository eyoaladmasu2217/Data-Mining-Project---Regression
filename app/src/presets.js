// Real listings from model_ready_bole_yeka.csv, one per verdict (details + asking price only)
const base = { offplan: false, penthouse: false, title_deed: false, amenity: false };

export const PRESETS = [
  { label: "Bole · 144 m² · 18M", ...base, region: "Bole", area_sqm: 144, bedrooms: 2, bathrooms: 2,
    furnishing: "Semi-Furnished", photo_count: 5, lister_type: "Unknown", price: 18000000 },
  { label: "Bole · 150 m² · 34M", ...base, region: "Bole", area_sqm: 150, bedrooms: 3, bathrooms: 2,
    furnishing: "Furnished", photo_count: 11, lister_type: "Agent", price: 34000000 },
  { label: "Yeka · 187 m² · 17M", ...base, region: "Yeka", area_sqm: 187, bedrooms: 3, bathrooms: 3,
    furnishing: "Furnished", photo_count: 8, lister_type: "Agent", price: 17000000 },
  { label: "Yeka · 215 m² · 10M", ...base, region: "Yeka", area_sqm: 215, bedrooms: 4, bathrooms: 3,
    furnishing: "Semi-Furnished", photo_count: 7, lister_type: "Agent", price: 10000000 },
];

export const DEFAULT_FORM = { ...PRESETS[1] };
