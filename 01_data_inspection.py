
import pandas as pd
import numpy as np

# Load original dataset
df = pd.read_csv("jiji_ethiopia_all_24k.csv")

print("\n========== DATASET OVERVIEW ==========")

print("Rows:", len(df))
print("Columns:", len(df.columns))

print("\n========== COLUMN NAMES ==========")
print(df.columns.tolist())

print("\n========== DATA TYPES ==========")
print(df.dtypes)

print("\n========== MISSING VALUES ==========")

missing = pd.DataFrame({
    "Missing Count": df.isnull().sum(),
    "Missing Percentage": (
        df.isnull().mean() * 100
    ).round(2)
})

print(missing.sort_values(
    "Missing Percentage",
    ascending=False
))

print("\n========== DUPLICATES ==========")

print("Exact duplicate rows:", df.duplicated().sum())

if "id" in df.columns:
    print("Duplicate listing IDs:", df["id"].duplicated().sum())

print("\n========== PROPERTY CATEGORIES ==========")

if "slug_category" in df.columns:
    print(df["slug_category"].value_counts())

print("\n========== REGIONS ==========")

if "region" in df.columns:
    print(df["region"].value_counts().head(20))

print("\n========== PROPERTY TYPES ==========")

if "Property Type" in df.columns:
    print(df["Property Type"].value_counts(dropna=False))

print("\n========== FURNISHING ==========")

if "Furnishing" in df.columns:
    print(df["Furnishing"].value_counts(dropna=False))

print("\n========== PHOTO COUNT ==========")

if "photo_count" in df.columns:
    print(df["photo_count"].describe())
else:
    print("WARNING: photo_count column does not exist!")

print("\n========== INSPECTION COMPLETE ==========")
