import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ==============================================================================
# STEP 0: LOAD RAW SCRAPED DATASET
# ==============================================================================
DATA_FILE = "jiji_ethiopia_all_24k.csv"
df = pd.read_csv(DATA_FILE)
print(f"0. Raw scraped rows: {len(df)}")

# ==============================================================================
# STEP 1: STANDARDIZE MISSING DATA LABELS
# ==============================================================================
df = df.replace(["NO DATA", "N/A", "n/a", "None", ""], np.nan)

# ==============================================================================
# STEP 2: DATA EXPLORATION & MISSINGNESS AUDIT
# ==============================================================================
print("\n--- Missing Value % Per Column (Raw Data) ---")
percent_missing = (df.isnull().sum() * 100 / len(df)).round(1)
print(percent_missing[percent_missing > 0].sort_values(ascending=False))

df["text_blob"] = (
    df["title"].fillna("") + " " + df["details_text"].fillna("")
).str.lower()

# ==============================================================================
# STEP 3: ADVISOR'S 3-LAYER SCOPE FILTERING
# ==============================================================================
# Layer 1: Purchases Only (Exclude Rentals & Misclassified Monthly Rent Ads)
rent_pattern = r"for rent|per month|/month|monthly|ይከራያል|ለኪራይ|ኪራይ"
df = df[
    df["slug_category"].isin(["houses-apartments-for-sale", "new-builds"])
    & (~df["text_blob"].str.contains(rent_pattern, regex=True))
].copy()
print(f"\n1. After Purchases-Only filter: {len(df)}")

# Layer 2: Personal Homes Only (Exclude Commercial, Office & Retail Spaces)
commercial_pattern = r"\boffice\b|\bshop\b|warehouse|commercial|store|ቢሮ|ሱቅ|መጋዘን|ንግድ"
df = df[~df["text_blob"].str.contains(commercial_pattern, regex=True)].copy()
print(f"2. After Personal-Homes-Only filter: {len(df)}")

# Layer 3: Apartments Only (Exclude Standalone Houses, Villas & Compounds)
prop_type = (
    df["Property Type"].fillna("").str.lower()
    if "Property Type" in df.columns
    else pd.Series("", index=df.index)
)
is_tagged_apt = prop_type.isin(["apartment", "flat"])
is_text_apt = (
    prop_type.eq("")
    & df["text_blob"].str.contains(r"apartment|አፓርታማ|አፓርትመንት", regex=True)
    & (~df["text_blob"].str.contains(r"\bvilla\b|\bcompound\b|g\+\d|ጊቢ|ቪላ", regex=True))
)
df = df[is_tagged_apt | is_text_apt].copy()
print(f"3. After Apartments-Only filter: {len(df)}")

# ==============================================================================
# STEP 4: CLEAN DEPENDENT VARIABLE (PRICE) & RESCUE FLOOR AREA (SQM)
# ==============================================================================
df["price_etb"] = pd.to_numeric(df["price_etb"], errors="coerce")

# Checks structured 'Property size' (lowercase s), 'Square meters', AND description text
def extract_sqm(row):
    for col_name in ["Property size", "Property Size", "Square meters"]:
        raw_val = str(row.get(col_name, ""))
        match = re.search(r"(\d+(?:\.\d+)?)", raw_val.replace(",", ""))
        if match:
            return float(match.group(1))
    text_match = re.search(
        r"(\d+(?:\.\d+)?)\s*(?:sqm|sq\.m|m2|ካሬ)", str(row["text_blob"])
    )
    return float(text_match.group(1)) if text_match else np.nan

df["area_sqm"] = df.apply(extract_sqm, axis=1)

pre_clean_price = df["price_etb"].dropna()
pre_clean_area = df["area_sqm"].dropna()

df = df[(df["price_etb"] >= 1_500_000) & (df["price_etb"] <= 500_000_000)].copy()
df = df[(df["area_sqm"] >= 25) & (df["area_sqm"] <= 600)].copy()

# ==============================================================================
# STEP 5: CLEAN & IMPUTE ROOM COUNTS (BEDROOMS & BATHROOMS)
# ==============================================================================
for col in ["Bedrooms", "Bathrooms"]:
    if col in df.columns:
        df[col.lower()] = pd.to_numeric(
            df[col].astype(str).str.extract(r"(\d+)")[0], errors="coerce"
        )
    else:
        df[col.lower()] = np.nan

print("\n--- Missing Room Counts Before Imputation ---")

print("Missing bedrooms:", df["bedrooms"].isnull().sum())
print("Missing bathrooms:", df["bathrooms"].isnull().sum())

print("\n--- Room Count Distributions ---")

print("Bedrooms:")
print(df["bedrooms"].value_counts(dropna=False).sort_index())

print("\nBathrooms:")
print(df["bathrooms"].value_counts(dropna=False).sort_index())

# Remove invalid bedroom and bathroom counts
df = df[
    (df["bedrooms"].isna() | df["bedrooms"].between(1, 8)) &
    (df["bathrooms"].isna() | df["bathrooms"].between(1, 8))
].copy()

# Impute remaining missing values using the median
df["bedrooms"] = df["bedrooms"].fillna(df["bedrooms"].median())
df["bathrooms"] = df["bathrooms"].fillna(df["bathrooms"].median())

# ==============================================================================
# STEP 6: FEATURE ENGINEERING & BINARY ENCODING (0 / 1)
# ==============================================================================
# Clean furnishing information
df["furnishing_status"] = (
    df["Furnishing"]
    .astype("string")
    .str.strip()
    .str.lower()
    .map({
        "furnished": "Furnished",
        "unfurnished": "Unfurnished",
        "semi-furnished": "Semi-Furnished"
    })
)

df["has_generator_or_lift"] = (
    df["text_blob"]
    .str.contains(r"generator|lift|elevator|ጄኔሬተር|ሊፍት", regex=True)
    .astype(int)
)
df["has_digital_map"] = (
    df["text_blob"]
    .str.contains(r"digital|ዲጂታል ካርታ|ካርታ", regex=True)
    .astype(int)
)

# ==============================================================================
# STEP 7: DEDUPLICATION, OUTLIER TRIMMING & LOG TRANSFORMATION
# ==============================================================================
# ==============================================================================

# ==============================================================================
# MANUAL DATA QUALITY CORRECTIONS AND EXCLUSIONS
# ==============================================================================

# 1. Correct verified listing prices

price_corrections = {
    "4017167": 8085000,
    "4123882": 28000000,
    "3775006": 11500000
}

correction_audit = []

for listing_id, correct_price in price_corrections.items():

    mask = df["id"].astype(str) == listing_id

    if mask.any():

        old_price = df.loc[mask, "price_etb"].iloc[0]

        df.loc[mask, "price_etb"] = correct_price

        correction_audit.append({
            "id": listing_id,
            "old_price_etb": old_price,
            "corrected_price_etb": correct_price,
            "reason": "Full price explicitly stated in listing description."
        })

        print(
            f"Corrected listing {listing_id}: "
            f"{old_price} -> {correct_price}"
        )

    else:
        print(f"WARNING: Listing {listing_id} was not found.")


# Save price correction audit

pd.DataFrame(correction_audit).to_csv(
    "price_corrections_audit.csv",
    index=False,
    encoding="utf-8-sig"
)


# 2. Exclude confirmed out-of-scope listing


exclusion_reasons = {
    "3965680": "Entire G+5 building for sale, not an individual apartment.",
    "3369258": "Listed price appears to be a 10% advance payment, not the full apartment price.",
    "3901417": "Listing price appears to represent a 30% down payment.",
    "712190": "Listing price appears to represent a 15% down payment.",
    "1072175": "Description explicitly identifies the property as a house.",
    "702100": "Advertises multiple apartments with different prices and sizes.",
    "4049029": "Description appears to describe a large residential house, not an individual apartment."
}


exclude_mask = df["id"].astype(str).isin(exclusion_reasons.keys())

excluded_df = df.loc[exclude_mask].copy()

if not excluded_df.empty:

    excluded_df["exclusion_reason"] = (
        excluded_df["id"].astype(str).map(exclusion_reasons)
    )

    excluded_df.to_csv(
        "excluded_listings_audit.csv",
        index=False,
        encoding="utf-8-sig"
    )

    df = df.loc[~exclude_mask].copy()

print(f"Manually excluded listings: {len(excluded_df)}")
print(f"Rows remaining: {len(df)}")


df = df.drop_duplicates(subset=["region", "area_sqm", "bedrooms", "price_etb"]).copy()
df["price_per_sqm"] = df["price_etb"] / df["area_sqm"]

#q_low, q_high = df["price_per_sqm"].quantile([0.02, 0.98])
#df = df[(df["price_per_sqm"] >= q_low) & (df["price_per_sqm"] <= q_high)].copy()
#df["log_price"] = np.log(df["price_etb"])

print(f"4. After full sanitization & deduplication (All Regions): {len(df)}")

# ==============================================================================
# STEP 8: REGION SAMPLE-SIZE AUDIT & BOLE VS. YEKA SPLIT
# ==============================================================================
print("\n--- Top 8 Sub-Cities in Clean Apartment Sales ---")
print(df["region"].value_counts().head(8))

df_bole = df[df["region"] == "Bole"].copy()
df_yeka = df[df["region"] == "Yeka"].copy()

print(f"\n==========================================")
print(f"FINAL SAMPLE SIZES FOR REGRESSION:")
print(f"  Bole Clean Apartments: {len(df_bole)} rows")
print(f"  Yeka Clean Apartments: {len(df_yeka)} rows")
print(f"==========================================")

export_cols = [
    "id",
    "title",
    "region",
    "price_etb",
    "area_sqm",
    "bedrooms",
    "bathrooms",
    "furnishing_status",
    "has_generator_or_lift",
    "has_digital_map",
    "photo_count",
    "price_per_sqm",
    "url"
]
df[df["region"].isin(["Bole", "Yeka"])][export_cols].to_csv(
    "jiji_bole_yeka_clean.csv", index=False, encoding="utf-8-sig"
)
df_bole[export_cols].to_csv("jiji_bole_clean.csv", index=False, encoding="utf-8-sig")
df_yeka[export_cols].to_csv("jiji_yeka_clean.csv", index=False, encoding="utf-8-sig")
print("SUCCESS: Saved jiji_bole_yeka_clean.csv, jiji_bole_clean.csv, and jiji_yeka_clean.csv!")
