import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ==============================================================================
# STEP 0: LOAD RAW SCRAPED DATASET
# ==============================================================================
# Read the raw Jiji Ethiopia property listings collected from the API.
DATA_FILE = "jiji_ethiopia_all_24k.csv"
df = pd.read_csv(DATA_FILE)
print(f"0. Raw scraped rows: {len(df)}")

# ==============================================================================
# STEP 1: STANDARDIZE MISSING DATA LABELS
# ==============================================================================
# Aligns with BITS Preprocessing Slides: sellers and web forms often store
# missing values as strings ("NO DATA", "N/A", ""). Convert all of them into
# standard np.nan so pandas functions (.isnull(), .fillna(), .dropna()) work properly.
df = df.replace(["NO DATA", "N/A", "n/a", "None", ""], np.nan)

# ==============================================================================
# STEP 2: DATA EXPLORATION & MISSINGNESS AUDIT
# ==============================================================================
# Calculate the percentage of missing values per column before cleaning.
# This provides empirical justification for which raw Jiji columns are usable
# and which sparse columns require text-mining rescue or exclusion.
print("\n--- Missing Value % Per Column (Raw Data) ---")
percent_missing = (df.isnull().sum() * 100 / len(df)).round(1)
print(percent_missing[percent_missing > 0].sort_values(ascending=False))

# Create a combined lowercase text field (title + description) so we can run
# bilingual (English + Amharic) keyword filtering and feature extraction.
df["text_blob"] = (
    df["title"].fillna("") + " " + df["details_text"].fillna("")
).str.lower()

# ==============================================================================
# STEP 3: ADVISOR'S 3-LAYER SCOPE FILTERING
# ==============================================================================
# Narrow the broad marketplace down to a single comparable residential segment
# so that different pricing regimes do not distort linear regression slopes.

# Layer 1: Purchases Only (Exclude Rentals & Misclassified Monthly Rent Ads)
# Monthly rentals (e.g., 80,000 ETB/mo) and outright sales (20M ETB) operate on
# completely different scales. We filter by category slug AND scrub out ads
# where brokers mistakenly posted rentals inside the "for sale" category.
rent_pattern = r"for rent|per month|/month|monthly|ይከራያል|ለኪራይ|ኪራይ"
df = df[
    df["slug_category"].isin(["houses-apartments-for-sale", "new-builds"])
    & (~df["text_blob"].str.contains(rent_pattern, regex=True))
].copy()
print(f"\n1. After Purchases-Only filter: {len(df)}")

# Layer 2: Personal Homes Only (Exclude Commercial, Office & Retail Spaces)
# Offices, shops, and warehouses are priced by commercial foot traffic and VAT
# rather than residential livability.
commercial_pattern = r"\boffice\b|\bshop\b|warehouse|commercial|store|ቢሮ|ሱቅ|መጋዘን|ንግድ"
df = df[~df["text_blob"].str.contains(commercial_pattern, regex=True)].copy()
print(f"2. After Personal-Homes-Only filter: {len(df)}")

# Layer 3: Apartments Only (Exclude Standalone Houses, Villas & Compounds)
# Standalone houses/villas include private land/compound value (50M-200M+ ETB),
# whereas apartments are priced on interior living area (sqm) and shared building
# amenities. We keep rows explicitly tagged as Apartment/Flat OR rows where
# Property Type is blank but the text clearly specifies an apartment (and not a villa/G+).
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
# Convert price to numeric; invalid text values become NaN.
df["price_etb"] = pd.to_numeric(df["price_etb"], errors="coerce")

# Extract apartment floor area in square meters (sqm):
# 1) First check Jiji's structured 'Property Size' attribute.
# 2) If missing, use regex to rescue the number from English ("135 sqm") or
#    Amharic ("135 ካሬ") description text.
def extract_sqm(row):
    raw_size = str(row.get("Property Size", ""))
    match = re.search(r"(\d+(?:\.\d+)?)", raw_size.replace(",", ""))
    if match:
        return float(match.group(1))
    text_match = re.search(
        r"(\d+(?:\.\d+)?)\s*(?:sqm|sq\.m|m2|ካሬ)", str(row["text_blob"])
    )
    return float(text_match.group(1)) if text_match else np.nan

df["area_sqm"] = df.apply(extract_sqm, axis=1)

# Save pre-cleaning distributions to generate Before vs. After boxplots for the report.
pre_clean_price = df["price_etb"].dropna()
pre_clean_area = df["area_sqm"].dropna()

# Apply realistic market bounds for Addis Ababa apartment sales:
# - Drop seller placeholder prices (< 1.5M ETB, e.g., "12 ETB") and typos (> 500M ETB).
# - Drop unrealistic floor sizes (< 25 sqm or > 600 sqm).
df = df[(df["price_etb"] >= 1_500_000) & (df["price_etb"] <= 500_000_000)].copy()
df = df[(df["area_sqm"] >= 25) & (df["area_sqm"] <= 600)].copy()

# ==============================================================================
# STEP 5: CLEAN & IMPUTE ROOM COUNTS (BEDROOMS & BATHROOMS)
# ==============================================================================
# Parse integer counts from strings like "3 bedrooms" or "2 bathrooms".
for col in ["Bedrooms", "Bathrooms"]:
    if col in df.columns:
        df[col.lower()] = pd.to_numeric(
            df[col].astype(str).str.extract(r"(\d+)")[0], errors="coerce"
        )
    else:
        df[col.lower()] = np.nan

# Aligns with BITS Imputation Slides: use MEDIAN imputation rather than mean
# because real estate room counts are skewed and contain high-end outliers.
df["bedrooms"] = df["bedrooms"].fillna(df["bedrooms"].median())
df["bathrooms"] = df["bathrooms"].fillna(df["bathrooms"].median())

# Keep realistic residential apartment bedroom counts (1 to 8 bedrooms).
df = df[(df["bedrooms"] >= 1) & (df["bedrooms"] <= 8)].copy()

# ==============================================================================
# STEP 6: FEATURE ENGINEERING & BINARY ENCODING (0 / 1)
# ==============================================================================
# Linear regression requires numeric inputs. Encode categorical/text indicators
# into binary (0/1) dummy features to test Research Question 2 (Turnkey & Amenities).

# 1 if explicitly listed as Furnished, 0 if Unfurnished/Semi-furnished/Unspecified
df["is_furnished"] = (
    df["Furnishing"].fillna("").str.lower().eq("furnished").astype(int)
    if "Furnishing" in df.columns
    else 0
)

# 1 if description highlights backup generator or elevator/lift (key Addis Ababa value drivers)
df["has_generator_or_lift"] = (
    df["text_blob"]
    .str.contains(r"generator|lift|elevator|ጄኔሬተር|ሊፍት", regex=True)
    .astype(int)
)

# 1 if listing advertises a digital title map/deed (ዲጂታል ካርታ)
df["has_digital_map"] = (
    df["text_blob"]
    .str.contains(r"digital|ዲጂታል ካርታ|ካርታ", regex=True)
    .astype(int)
)

# ==============================================================================
# STEP 7: DEDUPLICATION, OUTLIER TRIMMING & LOG TRANSFORMATION
# ==============================================================================
# Remove duplicate broker reposts: real estate agents frequently re-upload the
# exact same unit multiple times to stay at the top of search results.
df = df.drop_duplicates(subset=["region", "area_sqm", "bedrooms", "price_etb"]).copy()

# Engineer price_per_sqm (similar to a standardized price index) to detect subtle
# data-entry errors (e.g., a 150 sqm unit accidentally priced at 2M ETB).
df["price_per_sqm"] = df["price_etb"] / df["area_sqm"]

# Trim extreme bottom 2% and top 2% of price_per_sqm to remove entry errors
# while preserving genuine market variance across neighborhoods.
q_low, q_high = df["price_per_sqm"].quantile([0.02, 0.98])
df = df[(df["price_per_sqm"] >= q_low) & (df["price_per_sqm"] <= q_high)].copy()

# Apply natural log transformation to price_etb:
# Real estate prices are right-skewed; log(price) improves residual normality,
# stabilizes error variance, and lets OLS slopes be interpreted as % price changes.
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
print("Saved before_vs_after_boxplots.png!")

# ==============================================================================
# STEP 8: REGION SAMPLE-SIZE AUDIT & BOLE VS. YEKA SPLIT
# ==============================================================================
# Print the top 8 sub-cities by clean listing count to empirically verify
# that Bole and Yeka provide the largest sample sizes for separate regressions.
print("\n--- Top 8 Sub-Cities in Clean Apartment Sales ---")
