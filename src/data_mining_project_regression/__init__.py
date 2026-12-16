from __future__ import annotations

import argparse
from .benchmark import estimate_single_listing
from .features import DEFAULT_DATA_PATH
from .pipeline import fit_production_benchmark_models, run_full_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="data-mining-project-regression",
        description="Addis Ababa (Bole vs. Yeka) Apartment Pricing & Listing-Quality Regression Engine",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run-all", help="Run full OLS analysis, diagnostics, CV, charts, and listing scoring.")
    run_p.add_argument("--data", default=str(DEFAULT_DATA_PATH), help="Path to clean Bole/Yeka CSV.")
    run_p.add_argument("--out", default="outputs", help="Directory for output tables and figures.")

    est_p = sub.add_parser("estimate", help="Estimate fair market price and deal flag for a single apartment.")
    est_p.add_argument("--data", default=str(DEFAULT_DATA_PATH), help="Path to clean Bole/Yeka CSV.")
    est_p.add_argument("--region", required=True, choices=["Bole", "Yeka"], help="Sub-city.")
    est_p.add_argument("--area", type=float, required=True, help="Floor area in sqm (25–600).")
    est_p.add_argument("--bedrooms", type=int, required=True, help="Number of bedrooms (1–8).")
    est_p.add_argument("--bathrooms", type=int, required=True, help="Number of bathrooms.")
    est_p.add_argument(
        "--furnishing",
        default="Unfurnished",
        choices=["Unfurnished", "Semi-Furnished", "Furnished"],
        help="Furnishing tier.",
    )
    est_p.add_argument("--photos", type=int, default=7, help="Number of listing photos uploaded.")
    est_p.add_argument("--generator-or-lift", action="store_true", help="Set if building has generator/lift.")
    est_p.add_argument("--digital-map", action="store_true", help="Set if listing has a digital title map.")
    est_p.add_argument(
        "--listing-by",
        default="Unspecified",
        choices=["Unspecified", "Agent", "Developer", "Owner"],
        help="Seller type.",
    )
    est_p.add_argument("--new-build", action="store_true", help="Set if listing is a New Build.")
    est_p.add_argument("--asking-price", type=float, default=None, help="Optional asking price in ETB to flag.")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "run-all":
        run_full_pipeline(data_path=args.data, output_dir=args.out)
        return

    if args.command == "estimate":
        _, fits = fit_production_benchmark_models(data_path=args.data)
        res = estimate_single_listing(
            region_fits=fits,
            region=args.region,
            area_sqm=args.area,
            bedrooms=args.bedrooms,
            bathrooms=args.bathrooms,
            furnishing=args.furnishing,
            photo_count=args.photos,
            has_generator_or_lift=args.generator_or_lift,
            has_digital_map=args.digital_map,
            listing_by=args.listing_by,
            is_new_build=args.new_build,
            asking_price=args.asking_price,
        )
        print(f"\n=== Fair-Value Benchmark Estimate ({res['region']}) ===")
        print(f"Estimated Fair Price:   {res['predicted_price_etb']:>14,.0f} ETB")
        print(
            f"Recommended ±15% Band:  {res['recommended_band_low_etb']:>14,.0f} – "
            f"{res['recommended_band_high_etb']:,.0f} ETB"
        )
        print(
            f"90% Prediction Interval:{res['pi_low_90_etb']:>14,.0f} – "
            f"{res['pi_high_90_etb']:,.0f} ETB"
        )
        if "asking_price_etb" in res:
            print(f"\nAsking Price:           {res['asking_price_etb']:>14,.0f} ETB ({res['pct_diff_vs_fair']:+.1f}% vs. fair)")
            print(f"±15% Band Flag:         {res['pct_flag']}")
            print(f"90% PI Flag:            {res['pi_flag']}")
            print(f"Combined Verdict:       {res['combined_flag']}")
