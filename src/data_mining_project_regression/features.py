from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

DEFAULT_DATA_PATH = Path("jiji_bole_yeka_clean.csv")

CORE_FEATURES: list[str] = [
    "area_sqm",
    "bedrooms",
    "furnishing_furnished",
    "furnishing_semi",
    "is_new_build",
    "photo_count",
]

FULL_FEATURES: list[str] = [
    "area_sqm",
    "bedrooms",
    "bathrooms",
    "furnishing_furnished",
    "furnishing_semi",
    "is_new_build",
    "has_generator_or_lift",
    "has_digital_map",
    "seller_agent",
    "seller_developer",
    "seller_owner",
    "photo_count",
]

BINARY_COMPARISON_FEATURES: list[str] = [
    "area_sqm",
    "bedrooms",
    "bathrooms",
    "is_furnished",
    "has_generator_or_lift",
    "has_digital_map",
    "photo_count",
]

CORE_LOG_FEATURES: list[str] = [
    "log_area",
    "bedrooms",
    "furnishing_furnished",
    "furnishing_semi",
    "is_new_build",
    "photo_count",
]

FULL_LOG_FEATURES: list[str] = [
    "log_area",
    "bedrooms",
    "bathrooms",
    "furnishing_furnished",
    "furnishing_semi",
    "is_new_build",
    "has_generator_or_lift",
    "has_digital_map",
    "seller_agent",
    "seller_developer",
    "seller_owner",
    "photo_count",
]

BINARY_LOG_FEATURES: list[str] = [
    "log_area",
    "bedrooms",
    "bathrooms",
    "is_furnished",
    "has_generator_or_lift",
    "has_digital_map",
    "photo_count",
]

FEATURE_LABELS: dict[str, str] = {
    "const": "Intercept",
    "area_sqm": "Floor Area (per sqm)",
    "log_area": "Floor Area (+10% sqm, elasticity)",
    "bedrooms": "Bedrooms (per room)",
    "bathrooms": "Bathrooms (per room)",
    "furnishing_furnished": "Furnished (vs. Unfurnished)",
    "furnishing_semi": "Semi-Furnished (vs. Unfurnished)",
    "is_furnished": "Furnished (vs. All Other)",
    "is_new_build": "New Build Category",
    "has_generator_or_lift": "Generator / Lift Mentioned",
    "has_digital_map": "Digital Title Map Mentioned",
    "seller_agent": "Listed by Agent (vs. Unspecified)",
    "seller_developer": "Listed by Developer (vs. Unspecified)",
    "seller_owner": "Listed by Owner (vs. Unspecified)",
    "photo_count": "Photo Count (per photo)",
    "is_bole": "Bole Sub-City (vs. Yeka)",
}


def load_modeling_data(path: str | Path = DEFAULT_DATA_PATH) -> pd.DataFrame:
    """Load the cleaned Bole/Yeka dataset and engineer regression indicators."""
    df = pd.read_csv(path)
    df = df.dropna(subset=["price_etb", "log_price", "area_sqm", "bedrooms", "bathrooms", "photo_count"]).copy()

    furnishing = df["Furnishing"].fillna("Missing").astype(str).str.strip().str.lower()
    df["furnishing_clean"] = df["Furnishing"].fillna("New Build / Unspecified").astype(str).str.strip()
    df["furnishing_furnished"] = (furnishing == "furnished").astype(int)
    df["furnishing_semi"] = (furnishing == "semi-furnished").astype(int)
    df["is_new_build"] = (df["slug_category"].astype(str).str.strip().str.lower() == "new-builds").astype(int)

    listing_by = df["Listing by"].fillna("Unspecified").astype(str).str.strip().str.lower()
    df["listing_by_clean"] = df["Listing by"].fillna("Unspecified").astype(str).str.strip()
    df["seller_agent"] = (listing_by == "agent").astype(int)
    df["seller_developer"] = (listing_by == "developer").astype(int)
    df["seller_owner"] = (listing_by == "owner").astype(int)

    df["is_bole"] = (df["region"] == "Bole").astype(int)
    df["photo_count"] = df["photo_count"].astype(float)
    df["log_area"] = np.log(df["area_sqm"])

    return df.reset_index(drop=True)


def build_single_listing_features(
    area_sqm: float,
    bedrooms: int,
    bathrooms: int,
    furnishing: str,
    photo_count: int,
    has_generator_or_lift: bool = False,
    has_digital_map: bool = False,
    listing_by: str = "Unspecified",
    is_new_build: bool = False,
) -> pd.DataFrame:
    """Construct a single-row feature DataFrame aligned with FULL_FEATURES."""
    furn = furnishing.strip().lower()
    seller = listing_by.strip().lower()

    row = {
        "area_sqm": float(area_sqm),
        "log_area": float(np.log(area_sqm)),
        "bedrooms": float(bedrooms),
        "bathrooms": float(bathrooms),
        "furnishing_furnished": int(furn == "furnished"),
        "furnishing_semi": int(furn in ("semi-furnished", "semi_furnished", "semi")),
        "is_new_build": int(is_new_build),
        "has_generator_or_lift": int(has_generator_or_lift),
        "has_digital_map": int(has_digital_map),
        "seller_agent": int(seller == "agent"),
        "seller_developer": int(seller == "developer"),
        "seller_owner": int(seller == "owner"),
        "photo_count": float(photo_count),
    }
    return pd.DataFrame([row], columns=["area_sqm"] + FULL_LOG_FEATURES)
