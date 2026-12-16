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

