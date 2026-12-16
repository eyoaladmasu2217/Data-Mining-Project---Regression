from __future__ import annotations

from pathlib import Path
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import statsmodels.api as sm

from .features import FEATURE_LABELS
from .modeling import OLSFitResult

sns.set_theme(style="whitegrid", context="notebook")
REGION_PALETTE = {"Bole": "#1f77b4", "Yeka": "#d95f02"}


def plot_eda_distributions(df: pd.DataFrame, out_path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(13, 9))

    sns.histplot(
        data=df,
        x=df["price_etb"] / 1e6,
        hue="region",
        kde=True,
        stat="density",
        common_norm=False,
        palette=REGION_PALETTE,
        alpha=0.45,
        ax=axes[0, 0],
    )
    axes[0, 0].set_title("Asking Price Distribution (Million ETB)")
    axes[0, 0].set_xlabel("Price (Million ETB)")

    sns.boxplot(
        data=df,
        x="region",
        y=df["price_per_sqm"] / 1e3,
        hue="region",
        palette=REGION_PALETTE,
        legend=False,
        ax=axes[0, 1],
    )
    axes[0, 1].set_title("Price per Square Meter by Sub-City")
    axes[0, 1].set_xlabel("Sub-City")
    axes[0, 1].set_ylabel("Price / sqm (Thousand ETB)")

    sns.scatterplot(
        data=df,
        x="area_sqm",
        y=df["price_etb"] / 1e6,
        hue="region",
        palette=REGION_PALETTE,
        alpha=0.35,
        s=22,
        ax=axes[1, 0],
    )
    for region, color in REGION_PALETTE.items():
        sub = df[df["region"] == region]
        slope, intercept = np.polyfit(sub["area_sqm"], sub["price_etb"] / 1e6, 1)
        xs = np.linspace(sub["area_sqm"].min(), sub["area_sqm"].max(), 100)
        axes[1, 0].plot(xs, intercept + slope * xs, color=color, linewidth=2.2, label=f"{region} OLS trend")
    axes[1, 0].set_title("Floor Area vs. Asking Price (Bole vs. Yeka)")
    axes[1, 0].set_xlabel("Floor Area (sqm)")
    axes[1, 0].set_ylabel("Price (Million ETB)")

    sns.histplot(
        data=df,
        x="photo_count",
        hue="region",
        discrete=True,
        stat="probability",
        common_norm=False,
        multiple="dodge",
        shrink=0.8,
        palette=REGION_PALETTE,
        ax=axes[1, 1],
    )
    axes[1, 1].set_title("Photo Count Distribution by Sub-City")
    axes[1, 1].set_xlabel("Number of Photos Uploaded")
    axes[1, 1].set_ylabel("Proportion of Listings")

    fig.suptitle("Exploratory Analysis: Bole (n=1,494) vs. Yeka (n=410) Apartments for Sale", fontsize=14, fontweight="bold")
    plt.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def plot_coefficient_comparison(
    bole_fit: OLSFitResult,
    yeka_fit: OLSFitResult,
    out_path: Path,
) -> None:
    """Side-by-side forest plot of % price effects (log-price Full OLS) with 95% HC3 CIs."""
    selected = [
        "log_area",
        "bedrooms",
        "bathrooms",
        "furnishing_furnished",
        "furnishing_semi",
        "has_generator_or_lift",
        "has_digital_map",
        "seller_developer",
        "seller_agent",
        "seller_owner",
        "photo_count",
    ]
    comb = pd.concat([bole_fit.coef_table, yeka_fit.coef_table], ignore_index=True)
    comb = comb[comb["feature"].isin(selected)].copy()
    comb["plot_pct"] = comb["pct_effect"]
    comb["plot_lo"] = comb["pct_ci_low"]
    comb["plot_hi"] = comb["pct_ci_high"]

    labels = [
        "Floor Area (+10% sqm)" if f == "log_area" else FEATURE_LABELS.get(f, f)
        for f in selected
    ]
    y_pos = np.arange(len(selected))

    fig, ax = plt.subplots(figsize=(11, 7.5))
    ax.axvline(0, color="#333333", linestyle="--", linewidth=1.1)

    offsets = {"Bole": -0.16, "Yeka": 0.16}
    for region, color in REGION_PALETTE.items():
        sub = comb[comb["region"] == region].set_index("feature").loc[selected]
        ys = y_pos + offsets[region]
        xs = sub["plot_pct"].values
        err_lo = xs - sub["plot_lo"].values
        err_hi = sub["plot_hi"].values - xs
        ax.errorbar(
            xs,
            ys,
            xerr=[err_lo, err_hi],
            fmt="o",
            color=color,
            ecolor=color,
            elinewidth=2,
            capsize=4,
            markersize=7,
            label=f"{region} (n={int(bole_fit.summary_metrics['n'] if region == 'Bole' else yeka_fit.summary_metrics['n'])})",
        )

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlabel("Estimated Percentage Effect on Asking Price (%) — 95% HC3 Robust CI")
    ax.set_title("Q1 & Q2: Marginal % Price Effects — Bole vs. Yeka (Hedonic Log-Log OLS)", fontsize=12, fontweight="bold")
    ax.legend(loc="lower right", frameon=True)
    plt.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def plot_furnishing_and_amenities(
    df: pd.DataFrame,
    bole_fit: OLSFitResult,
    yeka_fit: OLSFitResult,
    out_path: Path,
) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))

    # Left: Observed Price/sqm across Furnishing tiers
    order = ["Unfurnished", "Semi-Furnished", "Furnished"]
    sub = df[df["Furnishing"].isin(order)].copy()
    sns.boxplot(
        data=sub,
        x="Furnishing",
        y=sub["price_per_sqm"] / 1e3,
        hue="region",
        order=order,
        palette=REGION_PALETTE,
        ax=axes[0],
    )
    axes[0].set_title("Observed Price/sqm by Furnishing Tier")
    axes[0].set_xlabel("Furnishing Status")
    axes[0].set_ylabel("Price / sqm (Thousand ETB)")

    # Right: Regression-adjusted % effects for Furnishing & Generator/Lift
    focus_feats = ["furnishing_furnished", "furnishing_semi", "has_generator_or_lift", "has_digital_map"]
    focus_labels = [
        "Furnished\n(vs. Unfurnished)",
        "Semi-Furnished\n(vs. Unfurnished)",
        "Generator / Lift\nMentioned",
        "Digital Map\nMentioned",
    ]
    comb = pd.concat([bole_fit.coef_table, yeka_fit.coef_table], ignore_index=True)
    x = np.arange(len(focus_feats))
    width = 0.35

    for idx_r, (region, color) in enumerate(REGION_PALETTE.items()):
        rsub = comb[(comb["region"] == region) & (comb["feature"].isin(focus_feats))].set_index("feature").loc[focus_feats]
        vals = rsub["pct_effect"].values
        err_lo = vals - rsub["pct_ci_low"].values
        err_hi = rsub["pct_ci_high"].values - vals
        offset = -width / 2 if idx_r == 0 else width / 2
        bars = axes[1].bar(
            x + offset,
            vals,
            width=width,
            color=color,
            alpha=0.85,
            yerr=[err_lo, err_hi],
            capsize=4,
            label=region,
        )
        for bar, pval, hi, lo in zip(bars, rsub["p_hc3"].values, rsub["pct_ci_high"].values, rsub["pct_ci_low"].values):
            sig = "***" if pval < 0.001 else "**" if pval < 0.01 else "*" if pval < 0.05 else "ns"
            y_text = (hi + 0.9) if bar.get_height() >= 0 else (lo - 1.1)
            axes[1].text(bar.get_x() + bar.get_width() / 2, y_text, sig, ha="center", va="center", fontsize=8.5, fontweight="bold")

    axes[1].axhline(0, color="#333333", linestyle="--", linewidth=1)
    axes[1].set_ylim(-21, 14)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(focus_labels)
    axes[1].set_ylabel("Regression-Adjusted Price Effect (%) ± 95% HC3 CI")
    axes[1].set_title("Q2: Controlled Furnishing & Amenity Premiums (Full OLS)")
    axes[1].legend()

    plt.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def plot_photo_count_effect(
    df: pd.DataFrame,
    bole_fit: OLSFitResult,
    yeka_fit: OLSFitResult,
    photo_tiers_df: pd.DataFrame,
    out_path: Path,
) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))

    # Left: Partial regression (added-variable style) holding all other Full controls constant
    for region, fit in [("Bole", bole_fit), ("Yeka", yeka_fit)]:
        sub = df[df["region"] == region].copy()
        other_cols = [c for c in fit.feature_cols if c != "photo_count"]
        X_other = sm.add_constant(sub[other_cols].astype(float), has_constant="add")
        y_resid = sm.OLS(sub["log_price"].astype(float), X_other).fit().resid
        x_resid = sm.OLS(sub["photo_count"].astype(float), X_other).fit().resid

        color = REGION_PALETTE[region]
        axes[0].scatter(x_resid, y_resid * 100.0, alpha=0.22, s=18, color=color)
        slope = float(fit.coef_table.loc[fit.coef_table["feature"] == "photo_count", "coef"].iloc[0])
        pval = float(fit.coef_table.loc[fit.coef_table["feature"] == "photo_count", "p_hc3"].iloc[0])
        xs = np.linspace(x_resid.min(), x_resid.max(), 100)
        axes[0].plot(
            xs,
            xs * slope * 100.0,
            color=color,
            linewidth=2.5,
            label=f"{region}: +{(np.exp(slope)-1)*100:.2f}% / photo (p={pval:.4f})",
        )

    axes[0].axhline(0, color="#555555", linestyle="--", linewidth=0.9)
    axes[0].set_title("Q3: Partial Effect of Photo Count (Holding Size & Controls Constant)")
    axes[0].set_xlabel("Photo Count Residual (Adjusted for Size & Controls)")
    axes[0].set_ylabel("Log-Price Residual (Approx. % Price Difference)")
    axes[0].legend()

    # Right: Photo count tier premiums vs <=5 photos (Jiji minimum baseline)
    tier_order = ["photos_6_7", "photos_8_10", "photos_11_plus"]
    tier_labels = ["6–7 photos\n(vs. ≤5)", "8–10 photos\n(vs. ≤5)", "11+ photos\n(vs. ≤5)"]
    x = np.arange(len(tier_order))
    width = 0.35

    for idx_r, (region, color) in enumerate(REGION_PALETTE.items()):
        rsub = photo_tiers_df[photo_tiers_df["region"] == region].set_index("feature").loc[tier_order]
        vals = rsub["pct_effect"].values
        err_lo = vals - rsub["pct_ci_low"].values
        err_hi = rsub["pct_ci_high"].values - vals
        offset = -width / 2 if idx_r == 0 else width / 2
        bars = axes[1].bar(
            x + offset,
            vals,
            width=width,
            color=color,
            alpha=0.85,
            yerr=[err_lo, err_hi],
            capsize=4,
            label=region,
        )
        for bar, pval, hi, lo in zip(bars, rsub["p_hc3"].values, rsub["pct_ci_high"].values, rsub["pct_ci_low"].values):
            sig = "***" if pval < 0.001 else "**" if pval < 0.01 else "*" if pval < 0.05 else "ns"
            y_text = (hi + 1.0) if bar.get_height() >= 0 else (lo - 1.2)
            axes[1].text(bar.get_x() + bar.get_width() / 2, y_text, sig, ha="center", va="center", fontsize=8.5, fontweight="bold")

    axes[1].axhline(0, color="#333333", linestyle="--", linewidth=1)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(tier_labels)
    axes[1].set_ylabel("Price Premium vs. ≤5 Photos (%) ± 95% HC3 CI")
    axes[1].set_title("Q3: Photo Tier Premiums Above Jiji Minimum (Full Controls)")
    axes[1].legend()

    plt.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def plot_ols_diagnostics(bole_fit: OLSFitResult, yeka_fit: OLSFitResult, out_path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(12, 9))

    for row_idx, (region, fit) in enumerate([("Bole", bole_fit), ("Yeka", yeka_fit)]):
        fitted = fit.ols_result.fittedvalues
        resid = fit.ols_result.resid
        color = REGION_PALETTE[region]

        axes[row_idx, 0].scatter(fitted, resid, alpha=0.3, s=18, color=color)
        axes[row_idx, 0].axhline(0, color="#222222", linestyle="--", linewidth=1.2)
        axes[row_idx, 0].set_title(f"{region} Full Log-Price OLS: Residuals vs. Fitted")
        axes[row_idx, 0].set_xlabel("Fitted log(Price)")
        axes[row_idx, 0].set_ylabel("Residuals")

        sm.qqplot(resid, line="45", fit=True, ax=axes[row_idx, 1], markerfacecolor=color, markeredgecolor=color, alpha=0.4, markersize=4)
        axes[row_idx, 1].set_title(f"{region} Full Log-Price OLS: Residual Q–Q Plot")

    plt.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def plot_pricing_benchmark(scored_df: pd.DataFrame, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.8))
    flag_palette = {
        "Strong Undervalued Deal": "#1b9e77",
        "Moderately Undervalued": "#66c2a5",
        "Fairly Priced": "#8da0cb",
        "Moderately Overpriced": "#fc8d62",
        "Strong Overpriced": "#e7298a",
    }
    flag_order = list(flag_palette.keys())

    for ax, region in zip(axes, ["Bole", "Yeka"]):
        sub = scored_df[scored_df["region"] == region]
        sns.scatterplot(
            data=sub,
            x=sub["predicted_price_etb"] / 1e6,
            y=sub["price_etb"] / 1e6,
            hue="combined_flag",
            hue_order=flag_order,
            palette=flag_palette,
            alpha=0.65,
            s=26,
            ax=ax,
        )
        max_val = max(sub["predicted_price_etb"].max(), sub["price_etb"].max()) / 1e6
        xs = np.linspace(0, max_val, 100)
        ax.plot(xs, xs, color="#222222", linestyle="-", linewidth=1.3, label="Fair Value (y = x)")
        ax.plot(xs, xs * 1.15, color="#666666", linestyle="--", linewidth=0.9, label="±15% Band")
        ax.plot(xs, xs * 0.85, color="#666666", linestyle="--", linewidth=0.9)
        ax.set_title(f"{region}: Pricing Benchmark & Deal Flags (n={len(sub)})", fontweight="bold")
        ax.set_xlabel("Model Fair-Value Estimate (Million ETB)")
        ax.set_ylabel("Actual Asking Price (Million ETB)")
        ax.set_xlim(0, min(max_val * 1.02, 75 if region == "Bole" else 55))
        ax.set_ylim(0, min(max_val * 1.02, 85 if region == "Bole" else 60))
        ax.legend(fontsize=8, loc="upper left", frameon=True)

    plt.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
