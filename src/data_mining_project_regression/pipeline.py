from __future__ import annotations

from pathlib import Path
import pandas as pd

from .benchmark import score_listings_dataset
from .features import (
    BINARY_COMPARISON_FEATURES,
    BINARY_LOG_FEATURES,
    CORE_FEATURES,
    CORE_LOG_FEATURES,
    DEFAULT_DATA_PATH,
    FULL_FEATURES,
    FULL_LOG_FEATURES,
    load_modeling_data,
)
from .modeling import (
    OLSFitResult,
    compute_ols_diagnostics,
    evaluate_predictive_cv,
    fit_ols_model,
    fit_photo_tier_analysis,
    fit_pooled_interaction_model,
)
from .plots import (
    plot_coefficient_comparison,
    plot_eda_distributions,
    plot_furnishing_and_amenities,
    plot_ols_diagnostics,
    plot_photo_count_effect,
    plot_pricing_benchmark,
)

OUTPUT_DIR = Path("outputs")
TABLES_DIR = OUTPUT_DIR / "tables"
FIGURES_DIR = OUTPUT_DIR / "figures"


def fit_production_benchmark_models(data_path: str | Path = DEFAULT_DATA_PATH) -> tuple[pd.DataFrame, dict[str, OLSFitResult]]:
    """Load clean data and fit the Full Hedonic Log-Log OLS models for Bole and Yeka."""
    df = load_modeling_data(data_path)
    fits = {
        region: fit_ols_model(
            df[df["region"] == region],
            FULL_LOG_FEATURES,
            "log_price",
            region=region,
            model_name="Full",
        )
        for region in ["Bole", "Yeka"]
    }
    return df, fits


def run_full_pipeline(
    data_path: str | Path = DEFAULT_DATA_PATH,
    output_dir: str | Path = OUTPUT_DIR,
) -> dict[str, pd.DataFrame]:
    """Run EDA, Core/Full OLS models, interaction tests, diagnostics, CV, charts, and deal scoring."""
    out_root = Path(output_dir)
    tables_dir = out_root / "tables"
    figures_dir = out_root / "figures"
    tables_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    df = load_modeling_data(data_path)
    print(f"Loaded {len(df)} complete-case Bole/Yeka listings (Bole={(df['region'] == 'Bole').sum()}, Yeka={(df['region'] == 'Yeka').sum()}).")

    # 1. Fit Core, Full, and Binary-Comparison models for both regions:
    #    - log_price uses Hedonic Log-Log (log_area) for % effects & unbiased benchmark pricing
    #    - price_etb uses Linear Level-Level (area_sqm) for direct marginal ETB/sqm values
    model_specs = [
        ("Core", CORE_FEATURES, CORE_LOG_FEATURES),
        ("Full", FULL_FEATURES, FULL_LOG_FEATURES),
        ("Binary_Comparison", BINARY_COMPARISON_FEATURES, BINARY_LOG_FEATURES),
    ]

    all_coef_tables: list[pd.DataFrame] = []
    all_fit_summaries: list[dict[str, object]] = []
    fits_lookup: dict[tuple[str, str, str], OLSFitResult] = {}

    for region in ["Bole", "Yeka"]:
        sub = df[df["region"] == region].copy()
        for model_name, lin_cols, log_cols in model_specs:
            fit_log = fit_ols_model(sub, log_cols, "log_price", region=region, model_name=model_name)
            fit_etb = fit_ols_model(sub, lin_cols, "price_etb", region=region, model_name=model_name)
            fits_lookup[(region, model_name, "log_price")] = fit_log
            fits_lookup[(region, model_name, "price_etb")] = fit_etb
            all_coef_tables.extend([fit_log.coef_table, fit_etb.coef_table])
            all_fit_summaries.extend([fit_log.summary_metrics, fit_etb.summary_metrics])

    coef_df = pd.concat(all_coef_tables, ignore_index=True)
    fit_summary_df = pd.DataFrame(all_fit_summaries)

    # 2. Pooled Bole vs. Yeka interaction tests (formal p-value on slope differences)
    inter_full_log = fit_pooled_interaction_model(df, FULL_LOG_FEATURES, "log_price", "Full")
    inter_full_etb = fit_pooled_interaction_model(df, FULL_FEATURES, "price_etb", "Full")
    inter_bin_log = fit_pooled_interaction_model(df, BINARY_LOG_FEATURES, "log_price", "Binary_Comparison")
    interactions_df = pd.concat([inter_full_log, inter_full_etb, inter_bin_log], ignore_index=True)

    # 3. OLS Diagnostics (VIF, Breusch-Pagan, Jarque-Bera, Shapiro-Wilk, Cook's D)
    vif_tables: list[pd.DataFrame] = []
    diag_rows: list[dict[str, object]] = []
    for region in ["Bole", "Yeka"]:
        sub = df[df["region"] == region].copy()
        for model_name in ["Core", "Full"]:
            for target in ["log_price", "price_etb"]:
                fit = fits_lookup[(region, model_name, target)]
                vif_df, diag = compute_ols_diagnostics(fit, sub)
                if target == "log_price":
                    vif_tables.append(vif_df)
                diag_rows.append(diag)

    vif_all_df = pd.concat(vif_tables, ignore_index=True)
    diag_df = pd.DataFrame(diag_rows)

    # 4. Photo Count Non-Linear Tier Analysis (Q3)
    photo_tiers_df = fit_photo_tier_analysis(df, FULL_LOG_FEATURES)

    # 5. Out-of-Sample Predictive Validation (scikit-learn 5-fold CV + 80/20 Holdout)
    cv_parts = []
    for region in ["Bole", "Yeka"]:
        sub = df[df["region"] == region].copy()
        for model_name, lin_cols, log_cols in [("Core", CORE_FEATURES, CORE_LOG_FEATURES), ("Full", FULL_FEATURES, FULL_LOG_FEATURES)]:
            cv_parts.append(evaluate_predictive_cv(sub, lin_cols, log_cols, region=region, model_name=model_name))
    cv_df = pd.concat(cv_parts, ignore_index=True)

    # 6. Practical Pricing Benchmark & Deal Flagger
    prod_fits = {
        "Bole": fits_lookup[("Bole", "Full", "log_price")],
        "Yeka": fits_lookup[("Yeka", "Full", "log_price")],
    }
    scored_df = score_listings_dataset(df, prod_fits, pct_threshold=15.0, alpha=0.10)
    flag_summary_df = (
        scored_df.groupby(["region", "combined_flag"], observed=False)
        .agg(
            count=("id", "count"),
            median_actual_etb=("price_etb", "median"),
            median_fair_etb=("predicted_price_etb", "median"),
            median_pct_diff=("pct_diff_vs_fair", "median"),
        )
        .reset_index()
    )
    flag_summary_df["pct_of_region"] = (
        flag_summary_df["count"] / flag_summary_df.groupby("region")["count"].transform("sum") * 100.0
    ).round(1)

    # 7. Save all CSV tables
    coef_df.to_csv(tables_dir / "ols_coefficients_all.csv", index=False)
    fit_summary_df.to_csv(tables_dir / "model_fit_summary.csv", index=False)
    interactions_df.to_csv(tables_dir / "bole_vs_yeka_interactions.csv", index=False)
    vif_all_df.to_csv(tables_dir / "vif_diagnostics.csv", index=False)
    diag_df.to_csv(tables_dir / "ols_assumption_diagnostics.csv", index=False)
    photo_tiers_df.to_csv(tables_dir / "photo_count_tiers.csv", index=False)
    cv_df.to_csv(tables_dir / "predictive_cv_metrics.csv", index=False)
    scored_df.to_csv(tables_dir / "scored_listings_benchmark.csv", index=False, encoding="utf-8-sig")
    flag_summary_df.to_csv(tables_dir / "deal_flag_summary.csv", index=False)

    # 8. Generate all charts
    plot_eda_distributions(df, figures_dir / "01_eda_distributions_bole_vs_yeka.png")
    plot_coefficient_comparison(prod_fits["Bole"], prod_fits["Yeka"], figures_dir / "02_q1_q2_coefficient_comparison.png")
    plot_furnishing_and_amenities(df, prod_fits["Bole"], prod_fits["Yeka"], figures_dir / "03_q2_furnishing_and_amenities.png")
    plot_photo_count_effect(df, prod_fits["Bole"], prod_fits["Yeka"], photo_tiers_df, figures_dir / "04_q3_photo_count_effect.png")
    plot_ols_diagnostics(prod_fits["Bole"], prod_fits["Yeka"], figures_dir / "05_ols_diagnostics_bole_yeka.png")
    plot_pricing_benchmark(scored_df, figures_dir / "06_pricing_benchmark_actual_vs_predicted.png")

    print(f"Saved 9 summary tables to {tables_dir}/ and 6 figures to {figures_dir}/.")
    return {
        "coef": coef_df,
        "fit_summary": fit_summary_df,
        "interactions": interactions_df,
        "vif": vif_all_df,
        "diagnostics": diag_df,
        "photo_tiers": photo_tiers_df,
        "cv": cv_df,
        "scored": scored_df,
        "flag_summary": flag_summary_df,
    }
