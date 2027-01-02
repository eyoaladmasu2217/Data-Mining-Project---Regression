"""Export the regional and within-size summaries from notebook 02."""
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent


def summarise(data):
    if data.id.isna().any() or not data.id.is_unique:
        raise ValueError("Expected one row per advertisement.")
    ads = data.assign(etb_per_sqm=data.price_etb / data.area_sqm)
    regional = ads.groupby("region").agg(
        listings=("id", "size"), median_price_etb=("price_etb", "median"),
        median_area_sqm=("area_sqm", "median"), median_etb_per_sqm=("etb_per_sqm", "median"),
        median_photos=("photo_count", "median"), price_skew=("price_etb", "skew"),
        log_price_skew=("log_price", "skew"),
    )
    ads["area_band"] = pd.cut(
        ads.area_sqm, [24, 100, 130, 160, 200, 600],
        labels=["up to 100", "101–130", "131–160", "161–200", "over 200"],
    )
    if ads.area_band.isna().any():
        raise ValueError("A floor area falls outside the notebook bands.")
    cells = ads[ads.bedrooms <= 4].groupby(
        ["region", "area_band", "bedrooms"], observed=True
    ).agg(listings=("id", "size"), median_price_etb=("price_etb", "median"))
    # Notebook 02 section 6.1 withholds medians for sparse cells.
    cells.loc[cells.listings < 10, "median_price_etb"] = float("nan")
    return regional, cells


if __name__ == "__main__":
    output = ROOT / "results/eda"
    output.mkdir(parents=True, exist_ok=True)
    regional, cells = summarise(pd.read_csv(ROOT / "data/model_ready_bole_yeka.csv"))
    regional.round(4).to_csv(output / "regional_summary.csv")
    cells.to_csv(output / "bedrooms_by_area.csv")
