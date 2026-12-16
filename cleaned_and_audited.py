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

df["bedrooms"] = df["bedrooms"].fillna(df["bedrooms"].median())
df["bathrooms"] = df["bathrooms"].fillna(df["bathrooms"].median())
df = df[(df["bedrooms"] >= 1) & (df["bedrooms"] <= 8)].copy()

# ==============================================================================
# STEP 6: FEATURE ENGINEERING & BINARY ENCODING (0 / 1)
# ==============================================================================
df["is_furnished"] = (
    df["Furnishing"].fillna("").str.lower().eq("furnished").astype(int)
    if "Furnishing" in df.columns
    else 0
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
df = df.drop_duplicates(subset=["region", "area_sqm", "bedrooms", "price_etb"]).copy()
df["price_per_sqm"] = df["price_etb"] / df["area_sqm"]

q_low, q_high = df["price_per_sqm"].quantile([0.02, 0.98])
df = df[(df["price_per_sqm"] >= q_low) & (df["price_per_sqm"] <= q_high)].copy()
df["log_price"] = np.log(df["price_etb"])

print(f"4. After full sanitization & deduplication (All Regions): {len(df)}")

# Generate Before vs. After Outlier Boxplots to visually validate data cleaning
fig, axes = plt.subplots(2, 2, figsize=(10, 6))
axes[0, 0].boxplot(pre_clean_price[pre_clean_price < 1e9])
axes[0, 0].set_title("Price (Before Outlier Bounds)")
axes[0, 1].boxplot(df["price_etb"])
axes[0, 1].set_title("Price (After Sanitization)")
axes[1, 0].boxplot(pre_clean_area[pre_clean_area < 2000])
axes[1, 0].set_title("Area sqm (Before Bounds)")
axes[1, 1].boxplot(df["area_sqm"])
axes[1, 1].set_title("Area sqm (After Sanitization)")
plt.tight_layout()
plt.savefig("before_vs_after_boxplots.png", dpi=150)
plt.close(fig)
print("Saved before_vs_after_boxplots.png!")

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

export_cols = [c for c in df.columns if c != "text_blob"]
df[df["region"].isin(["Bole", "Yeka"])][export_cols].to_csv(
    "jiji_bole_yeka_clean.csv", index=False, encoding="utf-8-sig"
)
df_bole[export_cols].to_csv("jiji_bole_clean.csv", index=False, encoding="utf-8-sig")
df_yeka[export_cols].to_csv("jiji_yeka_clean.csv", index=False, encoding="utf-8-sig")
print("SUCCESS: Saved jiji_bole_yeka_clean.csv, jiji_bole_clean.csv, and jiji_yeka_clean.csv!")
