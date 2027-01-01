"""Reproduce the duplicate counts and two worked examples from saved audits."""
from pathlib import Path

import pandas as pd


def main():
    folder = Path(__file__).resolve().parent / "results"
    rows = pd.read_csv(folder / "duplicate_audit.csv")
    for file in ["outlier_audit.csv", "missing_data_audit.csv"]:
        rows = rows.merge(pd.read_csv(folder / file), on=["id", "region"],
                          how="left", validate="one_to_one")
    if rows.outcome.isna().any() or rows.area_sqm.isna().any():
        raise ValueError("An audit is missing a listing. Regenerate notebook 01 outputs.")

    key = ["region", "area_sqm", "bedrooms", "price_etb"]
    shared = rows.duplicated(key, keep=False)
    if not shared.equals(rows.same_specs_and_price):
        raise ValueError("Four-field matches disagree with the saved audit.")
    groups = rows[shared].groupby(key)[["bathrooms", "furnishing"]].nunique()
    print(f"{shared.sum()} ads in {len(groups)} groups. "
          f"{groups.gt(1).any(axis=1).sum()} groups disagree on bathrooms or furnishing.")
    print(pd.crosstab(rows.decision, rows.outcome, margins=True))
    print("Representative ID identifies the retained copy. Group ID links similar ads.")
    fields = ["id", "price_etb", "representative_id", "group_id", "decision", "outcome"]
    print(rows.loc[rows.group_id.isin([1133110, 4139755]), fields].to_string(index=False))


if __name__ == "__main__":
    main()
