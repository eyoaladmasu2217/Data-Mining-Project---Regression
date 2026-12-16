import time
import random
import requests
import pandas as pd

CLEAN_FILE = "jiji_bole_yeka_clean.csv"
df = pd.read_csv(CLEAN_FILE)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://jiji.com.et",
}

session = requests.Session()
session.headers.update(HEADERS)

missing_mask = df["photo_count"].isna()
total_missing = missing_mask.sum()
print(f"Fetching photo_count for {total_missing} out of {len(df)} clean Bole/Yeka apartments...")

checked = 0
updated = 0

for idx, row in df[missing_mask].iterrows():
    ad_id = int(row["id"])
    url = "/".join(["https://jiji.com.et", "api_web", "v1", "advert", str(ad_id)])
    try:
        resp = session.get(url, timeout=15)
        if resp.status_code == 200:
            advert_data = resp.json().get("advert", {})
            images = advert_data.get("images", [])
            df.at[idx, "photo_count"] = len(images)
            updated += 1
        elif resp.status_code == 429:
            print("Rate limited (429) — sleeping 30 seconds...")
            time.sleep(30)
            continue
        elif resp.status_code == 404:
            # Mark deleted/expired ads as -1 so we don't re-query them on resume
            df.at[idx, "photo_count"] = -1

        checked += 1
        if checked % 100 == 0:
            print(f"Checked {checked}/{total_missing} | Populated: {updated} | Saving checkpoint...")
            df.to_csv(CLEAN_FILE, index=False, encoding="utf-8-sig")

        time.sleep(random.uniform(0.35, 0.65))

    except Exception as e:
        print(f"Error on ID {ad_id}: {e} — sleeping 5s...")
        time.sleep(5)

# Convert any -1 (expired ads) back to NaN before final save
df["photo_count"] = df["photo_count"].replace(-1, pd.NA)

df.to_csv(CLEAN_FILE, index=False, encoding="utf-8-sig")
df[df["region"] == "Bole"].to_csv("jiji_bole_clean.csv", index=False, encoding="utf-8-sig")
df[df["region"] == "Yeka"].to_csv("jiji_yeka_clean.csv", index=False, encoding="utf-8-sig")
print(f"\nDone! Populated photo_count for {df['photo_count'].notna().sum()} / {len(df)} clean rows.")
