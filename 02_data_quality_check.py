
import pandas as pd
import numpy as np

df = pd.read_csv("jiji_ethiopia_all_24k.csv")

print("\n========== 1. CATEGORY NAME ==========")

print(df["category_name"].value_counts(dropna=False))

print("\n========== 2. APARTMENT KEYWORDS ==========")

# Inspect examples of sale listings
sales = df[df["slug_category"] == "houses-apartments-for-sale"]

print("\nSample listing titles:")
print(sales["title"].head(30).to_string(index=False))

print("\n========== 3. PROPERTY SIZE ==========")

print("\nProperty size statistics:")
print(df["Property size"].describe())

print("\nSquare meters statistics:")
print(df["Square meters"].describe())

print("\nRows where both area columns have values:")
print(
    df[["Property size", "Square meters"]]
    .dropna()
    .head(20)
)

print("\n========== 4. PHOTO COUNT ==========")

print(df["photo_count"].value_counts(dropna=False).sort_index())

print("\nPhoto count by region:")
print(
    df.groupby("region")["photo_count"]
    .agg(["count", "mean", "min", "max"])
)

print("\n========== 5. PRICE PERIOD ==========")

print(df["price_period"].value_counts(dropna=False))

print("\n========== 6. FURNISHING ==========")

print(df["Furnishing"].value_counts(dropna=False))

print("\nFurnishing by region:")
print(pd.crosstab(df["region"], df["Furnishing"]))

print("\n========== 7. Bole vs Yeka ==========")

target = df[
    (df["region"].isin(["Bole", "Yeka"])) &
    (df["slug_category"] == "houses-apartments-for-sale")
]

print("Bole and Yeka sale listings:", len(target))

print("\nListings by region:")
print(target["region"].value_counts())

print("\n========== 8. SAMPLE DESCRIPTIONS ==========")

for _, row in sales.head(10).iterrows():
    print("\nTITLE:", row["title"])
    print("DETAILS:", str(row["details_text"])[:500])

print("\n========== QUALITY CHECK COMPLETE ==========")
