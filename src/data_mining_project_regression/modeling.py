from __future__ import annotations

from dataclasses import dataclass
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error, r2_score, root_mean_squared_error
from sklearn.model_selection import KFold, train_test_split
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.outliers_influence import variance_inflation_factor

from .features import FEATURE_LABELS


@dataclass
class OLSFitResult:
    region: str
    model_name: str
    target: str
    feature_cols: list[str]
    ols_result: sm.regression.linear_model.RegressionResultsWrapper
    hc3_result: sm.regression.linear_model.RegressionResultsWrapper
    coef_table: pd.DataFrame
    summary_metrics: dict[str, float | int | str]
    smearing_factor: float


def fit_ols_model(
    df: pd.DataFrame,
    feature_cols: list[str],
    target_col: str,
    region: str,
    model_name: str,
) -> OLSFitResult:
    """Fit OLS with both classical and HC3 heteroscedasticity-robust inference."""
    X = sm.add_constant(df[feature_cols].astype(float), has_constant="add")
    y = df[target_col].astype(float)

    ols_res = sm.OLS(y, X).fit()
    hc3_res = ols_res.get_robustcov_results(cov_type="HC3")

    ci_hc3 = pd.DataFrame(hc3_res.conf_int(), index=X.columns, columns=["ci_low_95", "ci_high_95"])
    params = pd.Series(hc3_res.params, index=X.columns)
    bse_hc3 = pd.Series(hc3_res.bse, index=X.columns)
    tvals_hc3 = pd.Series(hc3_res.tvalues, index=X.columns)
    pvals_hc3 = pd.Series(hc3_res.pvalues, index=X.columns)

    rows = []
    for feat in X.columns:
        b = float(params[feat])
        lo = float(ci_hc3.loc[feat, "ci_low_95"])
        hi = float(ci_hc3.loc[feat, "ci_high_95"])
        p = float(pvals_hc3[feat])
        sig = "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else "." if p < 0.10 else ""
        rec: dict[str, object] = {
            "region": region,
            "model": model_name,
            "target": target_col,
            "feature": feat,
            "label": FEATURE_LABELS.get(feat, feat),
            "coef": b,
            "se_ols": float(ols_res.bse[feat]),
            "se_hc3": float(bse_hc3[feat]),
            "t_hc3": float(tvals_hc3[feat]),
            "p_hc3": p,
            "sig": sig,
            "ci_low_95": lo,
            "ci_high_95": hi,
        }
        if target_col == "log_price" and feat != "const":
            if feat == "log_area" or feat.endswith("_x_log_area"):
                # Exact % price change for a +10% increase in floor area
                rec["pct_effect"] = (1.10**b - 1.0) * 100.0
                rec["pct_ci_low"] = (1.10**lo - 1.0) * 100.0
                rec["pct_ci_high"] = (1.10**hi - 1.0) * 100.0
            else:
                rec["pct_effect"] = (np.exp(b) - 1.0) * 100.0
                rec["pct_ci_low"] = (np.exp(lo) - 1.0) * 100.0
                rec["pct_ci_high"] = (np.exp(hi) - 1.0) * 100.0
        else:
            rec["pct_effect"] = np.nan
            rec["pct_ci_low"] = np.nan
            rec["pct_ci_high"] = np.nan
        rows.append(rec)

    coef_table = pd.DataFrame(rows)

    # Duan's smearing estimator for unbiased back-transformation of log_price to ETB
    smearing = float(np.mean(np.exp(ols_res.resid))) if target_col == "log_price" else 1.0

    summary_metrics: dict[str, float | int | str] = {
        "region": region,
        "model": model_name,
        "target": target_col,
        "n": int(ols_res.nobs),
        "k_features": len(feature_cols),
        "r2": float(ols_res.rsquared),
        "adj_r2": float(ols_res.rsquared_adj),
        "f_stat_hc3": float(np.squeeze(hc3_res.fvalue)),
        "f_pval_hc3": float(np.squeeze(hc3_res.f_pvalue)),
        "aic": float(ols_res.aic),
        "bic": float(ols_res.bic),
        "rmse_in_sample": float(np.sqrt(np.mean(ols_res.resid**2))),
        "smearing_factor": smearing,
    }

    return OLSFitResult(
        region=region,
        model_name=model_name,
        target=target_col,
        feature_cols=feature_cols,
        ols_result=ols_res,
        hc3_result=hc3_res,
        coef_table=coef_table,
        summary_metrics=summary_metrics,
        smearing_factor=smearing,
    )


def compute_ols_diagnostics(fit: OLSFitResult, df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, float | int | str]]:
    """Compute VIF table, Breusch-Pagan, normality, and Cook's distance diagnostics."""
    X = sm.add_constant(df[fit.feature_cols].astype(float), has_constant="add")
    vif_rows = []
    for i, col in enumerate(X.columns):
        if col == "const":
            continue
        vif_rows.append(
            {
                "region": fit.region,
                "model": fit.model_name,
                "feature": col,
                "label": FEATURE_LABELS.get(col, col),
                "vif": float(variance_inflation_factor(X.values, i)),
            }
        )
    vif_df = pd.DataFrame(vif_rows)

    resid = fit.ols_result.resid.values
    bp_lm, bp_lm_p, bp_f, bp_f_p = het_breuschpagan(resid, X.values)
    jb_stat, jb_p = stats.jarque_bera(resid)
    shapiro_sample = resid if len(resid) <= 5000 else np.random.default_rng(42).choice(resid, 5000, replace=False)
    sw_stat, sw_p = stats.shapiro(shapiro_sample)

    influence = fit.ols_result.get_influence()
    cooks_d = influence.cooks_distance[0]
    cooks_thresh = 4.0 / len(resid)

    diag_summary: dict[str, float | int | str] = {
        "region": fit.region,
        "model": fit.model_name,
        "target": fit.target,
        "n": int(len(resid)),
        "max_vif": float(vif_df["vif"].max()),
        "bp_lm_stat": float(bp_lm),
        "bp_lm_pval": float(bp_lm_p),
        "bp_f_pval": float(bp_f_p),
        "jb_stat": float(jb_stat),
        "jb_pval": float(jb_p),
        "shapiro_stat": float(sw_stat),
        "shapiro_pval": float(sw_p),
        "resid_skew": float(stats.skew(resid)),
        "resid_kurtosis_excess": float(stats.kurtosis(resid)),
        "cooks_threshold_4_over_n": float(cooks_thresh),
        "n_influential_cooks": int(np.sum(cooks_d > cooks_thresh)),
        "max_cooks_d": float(np.max(cooks_d)),
    }
    return vif_df, diag_summary


def fit_pooled_interaction_model(
    df: pd.DataFrame,
    feature_cols: list[str],
    target_col: str,
    model_name: str,
) -> pd.DataFrame:
    """Fit a pooled OLS model with is_bole * feature interactions to test Bole vs. Yeka differences."""
    work = df[feature_cols + ["is_bole", target_col]].copy()
    interaction_cols = []
    for col in feature_cols:
        inter_name = f"is_bole_x_{col}"
        work[inter_name] = work["is_bole"].astype(float) * work[col].astype(float)
        interaction_cols.append(inter_name)

    all_cols = feature_cols + ["is_bole"] + interaction_cols
    fit = fit_ols_model(work, all_cols, target_col, region="Pooled (Bole vs Yeka)", model_name=model_name)

    inter_df = fit.coef_table[fit.coef_table["feature"].str.startswith("is_bole_x_")].copy()
    inter_df["base_feature"] = inter_df["feature"].str.replace("is_bole_x_", "", regex=False)
    inter_df["base_label"] = inter_df["base_feature"].map(lambda c: FEATURE_LABELS.get(c, c))
    return inter_df.reset_index(drop=True)


def fit_photo_tier_analysis(df: pd.DataFrame, base_controls: list[str]) -> pd.DataFrame:
    """Estimate non-linear photo_count tier effects (6-7, 8-10, 11+ vs <=5 Jiji baseline) holding controls constant."""
    controls = [c for c in base_controls if c != "photo_count"]
    work = df.copy()
    work["photo_tier"] = pd.cut(
        work["photo_count"],
        bins=[-1, 5, 7, 10, 100],
        labels=["0-5", "6-7", "8-10", "11+"],
    )
    work["photos_6_7"] = (work["photo_tier"] == "6-7").astype(int)
    work["photos_8_10"] = (work["photo_tier"] == "8-10").astype(int)
    work["photos_11_plus"] = (work["photo_tier"] == "11+").astype(int)

    tier_cols = ["photos_6_7", "photos_8_10", "photos_11_plus"]
    results = []
    for region in ["Bole", "Yeka"]:
        sub = work[work["region"] == region].copy()
        fit = fit_ols_model(sub, controls + tier_cols, "log_price", region=region, model_name="Full_PhotoTiers")
        tier_rows = fit.coef_table[fit.coef_table["feature"].isin(tier_cols)].copy()
        counts = sub["photo_tier"].value_counts().to_dict()
        tier_rows["tier_label"] = tier_rows["feature"].map(
            {
                "photos_6_7": "6–7 photos (vs. ≤5)",
                "photos_8_10": "8–10 photos (vs. ≤5)",
                "photos_11_plus": "11+ photos (vs. ≤5)",
            }
        )
        tier_rows["tier_n"] = tier_rows["feature"].map(
            {
                "photos_6_7": counts.get("6-7", 0),
                "photos_8_10": counts.get("8-10", 0),
                "photos_11_plus": counts.get("11+", 0),
            }
        )
        tier_rows["baseline_0_5_n"] = counts.get("0-5", 0)
        results.append(tier_rows)

    return pd.concat(results, ignore_index=True)


def evaluate_predictive_cv(
    df: pd.DataFrame,
    linear_feature_cols: list[str],
    log_feature_cols: list[str],
    region: str,
    model_name: str,
    n_splits: int = 5,
    random_state: int = 42,
) -> pd.DataFrame:
    """Evaluate 5-fold CV and 80/20 holdout predictive accuracy in ETB across level, log-level, and log-log specs."""
    X_lin = df[linear_feature_cols].astype(float).values
    X_log = df[log_feature_cols].astype(float).values
    y_etb = df["price_etb"].astype(float).values
    y_log = df["log_price"].astype(float).values

    kf = KFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    records = []

    specs = [
        ("level_etb", X_lin, False),
        ("log_level_etb", X_lin, True),
        ("log_log_etb", X_log, True),
    ]

    for spec, X, is_log in specs:
        cv_r2, cv_rmse, cv_mae, cv_mape, cv_log_r2 = [], [], [], [], []
        for tr, va in kf.split(X):
            lr = LinearRegression()
            if not is_log:
                lr.fit(X[tr], y_etb[tr])
                preds = lr.predict(X[va])
            else:
                lr.fit(X[tr], y_log[tr])
                log_pred = lr.predict(X[va])
                cv_log_r2.append(r2_score(y_log[va], log_pred))
                smear = float(np.mean(np.exp(y_log[tr] - lr.predict(X[tr]))))
                preds = np.exp(log_pred) * smear
            cv_r2.append(r2_score(y_etb[va], preds))
            cv_rmse.append(root_mean_squared_error(y_etb[va], preds))
            cv_mae.append(mean_absolute_error(y_etb[va], preds))
            cv_mape.append(mean_absolute_percentage_error(y_etb[va], preds) * 100.0)

        X_tr, X_te, y_tr_etb, y_te_etb, y_tr_log, y_te_log = train_test_split(
            X, y_etb, y_log, test_size=0.2, random_state=random_state
        )
        lr_hold = LinearRegression()
        if not is_log:
            lr_hold.fit(X_tr, y_tr_etb)
            hold_preds = lr_hold.predict(X_te)
            hold_log_r2 = np.nan
        else:
            lr_hold.fit(X_tr, y_tr_log)
            hold_log_pred = lr_hold.predict(X_te)
            hold_log_r2 = float(r2_score(y_te_log, hold_log_pred))
            smear_hold = float(np.mean(np.exp(y_tr_log - lr_hold.predict(X_tr))))
            hold_preds = np.exp(hold_log_pred) * smear_hold

        records.append(
            {
                "region": region,
                "model": model_name,
                "spec": spec,
                "n": len(df),
                "cv5_log_r2_mean": float(np.mean(cv_log_r2)) if cv_log_r2 else np.nan,
                "cv5_r2_mean": float(np.mean(cv_r2)),
                "cv5_r2_std": float(np.std(cv_r2)),
                "cv5_rmse_etb": float(np.mean(cv_rmse)),
                "cv5_mae_etb": float(np.mean(cv_mae)),
                "cv5_mape_pct": float(np.mean(cv_mape)),
                "holdout20_log_r2": hold_log_r2,
                "holdout20_r2": float(r2_score(y_te_etb, hold_preds)),
                "holdout20_rmse_etb": float(root_mean_squared_error(y_te_etb, hold_preds)),
                "holdout20_mae_etb": float(mean_absolute_error(y_te_etb, hold_preds)),
                "holdout20_mape_pct": float(mean_absolute_percentage_error(y_te_etb, hold_preds) * 100.0),
            }
        )

    return pd.DataFrame(records)
