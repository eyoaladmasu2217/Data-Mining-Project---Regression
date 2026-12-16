from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

from .features import FULL_LOG_FEATURES, build_single_listing_features
from .modeling import OLSFitResult


def classify_listing_price(
    actual_price: float,
    predicted_price: float,
    pi_low: float,
    pi_high: float,
    pct_threshold: float = 15.0,
) -> tuple[float, str, str, str]:
    """Classify a listing against both a ±percentage band and a 90% prediction interval."""
    pct_diff = ((actual_price - predicted_price) / predicted_price) * 100.0

    if pct_diff < -pct_threshold:
        pct_flag = f"Undervalued (<-{pct_threshold:.0f}%)"
    elif pct_diff > pct_threshold:
        pct_flag = f"Overpriced (>+{pct_threshold:.0f}%)"
    else:
        pct_flag = f"Fairly Priced (±{pct_threshold:.0f}%)"

    if actual_price < pi_low:
        pi_flag = "Below 90% PI"
    elif actual_price > pi_high:
        pi_flag = "Above 90% PI"
    else:
        pi_flag = "Within 90% PI"

    if actual_price < pi_low and pct_diff < -pct_threshold:
        combined = "Strong Undervalued Deal"
    elif pct_diff < -pct_threshold:
        combined = "Moderately Undervalued"
    elif actual_price > pi_high and pct_diff > pct_threshold:
        combined = "Strong Overpriced"
    elif pct_diff > pct_threshold:
        combined = "Moderately Overpriced"
    else:
        combined = "Fairly Priced"

    return pct_diff, pct_flag, pi_flag, combined


def score_listings_dataset(
    df: pd.DataFrame,
    region_fits: dict[str, OLSFitResult],
    pct_threshold: float = 15.0,
    alpha: float = 0.10,
) -> pd.DataFrame:
    """Score every listing using its sub-city Full log-price OLS model and flag deals."""
    scored_parts = []

    for region, fit in region_fits.items():
        sub = df[df["region"] == region].copy()
        X = sm.add_constant(sub[fit.feature_cols].astype(float), has_constant="add")
        pred_frame = fit.ols_result.get_prediction(X).summary_frame(alpha=alpha)

        sub["predicted_price_etb"] = np.exp(pred_frame["mean"].values) * fit.smearing_factor
        sub["pi_low_90_etb"] = np.exp(pred_frame["obs_ci_lower"].values)
        sub["pi_high_90_etb"] = np.exp(pred_frame["obs_ci_upper"].values)
        sub["residual_etb"] = sub["price_etb"] - sub["predicted_price_etb"]

        pct_diffs, pct_flags, pi_flags, combined_flags = [], [], [], []
        for actual, pred, lo, hi in zip(
            sub["price_etb"].values,
            sub["predicted_price_etb"].values,
            sub["pi_low_90_etb"].values,
            sub["pi_high_90_etb"].values,
        ):
            pd_val, pf, pif, cf = classify_listing_price(actual, pred, lo, hi, pct_threshold=pct_threshold)
            pct_diffs.append(pd_val)
            pct_flags.append(pf)
            pi_flags.append(pif)
            combined_flags.append(cf)

        sub["pct_diff_vs_fair"] = np.round(pct_diffs, 2)
        sub["pct_flag"] = pct_flags
        sub["pi_flag"] = pi_flags
        sub["combined_flag"] = combined_flags
        scored_parts.append(sub)

    scored = pd.concat(scored_parts, ignore_index=True)
    export_cols = [
        "id",
        "region",
        "title",
        "area_sqm",
        "bedrooms",
        "bathrooms",
        "furnishing_clean",
        "listing_by_clean",
        "has_generator_or_lift",
        "has_digital_map",
        "photo_count",
        "price_etb",
        "predicted_price_etb",
        "pi_low_90_etb",
        "pi_high_90_etb",
        "residual_etb",
        "pct_diff_vs_fair",
        "pct_flag",
        "pi_flag",
        "combined_flag",
        "url",
    ]
    return scored[export_cols].sort_values(["region", "pct_diff_vs_fair"]).reset_index(drop=True)


def estimate_single_listing(
    region_fits: dict[str, OLSFitResult],
    region: str,
    area_sqm: float,
    bedrooms: int,
    bathrooms: int,
    furnishing: str = "Unfurnished",
    photo_count: int = 7,
    has_generator_or_lift: bool = False,
    has_digital_map: bool = False,
    listing_by: str = "Unspecified",
    is_new_build: bool = False,
    asking_price: float | None = None,
    pct_threshold: float = 15.0,
) -> dict[str, object]:
    """Estimate fair market price, 90% prediction interval, and optional deal flag for one apartment."""
    region_key = region.strip().title()
    if region_key not in region_fits:
        raise ValueError(f"Unsupported region '{region}'. Choose from: {list(region_fits.keys())}")

    fit = region_fits[region_key]
    feat_df = build_single_listing_features(
        area_sqm=area_sqm,
        bedrooms=bedrooms,
        bathrooms=bathrooms,
        furnishing=furnishing,
        photo_count=photo_count,
        has_generator_or_lift=has_generator_or_lift,
        has_digital_map=has_digital_map,
        listing_by=listing_by,
        is_new_build=is_new_build,
    )
    X_new = sm.add_constant(feat_df[FULL_LOG_FEATURES].astype(float), has_constant="add")
    pred_frame = fit.ols_result.get_prediction(X_new).summary_frame(alpha=0.10)

    fair_price = float(np.exp(pred_frame["mean"].iloc[0]) * fit.smearing_factor)
    pi_low = float(np.exp(pred_frame["obs_ci_lower"].iloc[0]))
    pi_high = float(np.exp(pred_frame["obs_ci_upper"].iloc[0]))

    result: dict[str, object] = {
        "region": region_key,
        "predicted_price_etb": fair_price,
        "recommended_band_low_etb": fair_price * (1.0 - pct_threshold / 100.0),
        "recommended_band_high_etb": fair_price * (1.0 + pct_threshold / 100.0),
        "pi_low_90_etb": pi_low,
        "pi_high_90_etb": pi_high,
    }

    if asking_price is not None:
        pct_diff, pct_flag, pi_flag, combined = classify_listing_price(
            asking_price, fair_price, pi_low, pi_high, pct_threshold=pct_threshold
        )
        result.update(
            {
                "asking_price_etb": float(asking_price),
                "pct_diff_vs_fair": round(pct_diff, 2),
                "pct_flag": pct_flag,
                "pi_flag": pi_flag,
                "combined_flag": combined,
            }
        )

    return result
