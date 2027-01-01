import os
import time
import random
import requests
import pandas as pd

from redact_contacts import redact_frame  # never save sellers' phone numbers

API_URL = "https://jiji.com.et" + "/api_web/v1/listing"
DATA_FILE = "data/jiji_ethiopia_all_24k.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://jiji.com.et",
}

# Skips houses-apartments-for-sale so it never re-scrapes your 13,977 rows
REMAINING_SLUGS = [
    "new-builds",
    "houses-apartments-for-rent",
    "land-and-plots-for-sale",
    "land-and-plots-for-rent",
    "commercial-property-for-sale",
    "commercial-property-for-rent",
    "short-let",
    "event-centers-venues-and-workstations",
    "real-estate",
]

def scrape_remaining():
    if os.path.exists(DATA_FILE):
        existing_df = pd.read_csv(DATA_FILE)
        all_rows = existing_df.to_dict(orient="records")
        seen_ids = set(existing_df["id"].dropna().astype(int))
        print(f"Loaded {len(all_rows)} existing rows from {DATA_FILE}.")
    else:
        all_rows = []
        seen_ids = set()

    session = requests.Session()
    session.headers.update(HEADERS)

    for slug in REMAINING_SLUGS:
        page = 1
        print(f"\n--- Scraping {slug} ---")

        while True:
            params = {
                "slug": slug,
                "page": page,
                "webp": "true",
            }
            try:
                resp = session.get(API_URL, params=params, timeout=25)

                if resp.status_code == 429:
                    print(f"[{slug}] Rate limited (429). Sleeping 30s...")
                    time.sleep(30)
                    continue
                if resp.status_code != 200:
                    print(f"[{slug}] Finished at page {page} (HTTP {resp.status_code}).")
                    break

                data = resp.json()
                adverts = data.get("adverts_list", {}).get("adverts", [])

                if not adverts:
                    print(f"[{slug}] Finished at page {page} (empty list).")
                    break

                new_in_page = 0
                for ad in adverts:
                    ad_id = ad.get("id")
                    if ad_id in seen_ids:
                        continue
                    seen_ids.add(ad_id)
                    new_in_page += 1

                    attrs = {
                        item.get("name"): item.get("value")
                        for item in ad.get("attrs", [])
                        if item.get("name")
                    }

                    row = {
                        "id": ad_id,
                        "slug_category": slug,
                        "category_name": ad.get("category_name"),
                        "title": ad.get("title"),
                        "price_etb": ad.get("price_obj", {}).get("value"),
                        "price_period": ad.get("price_obj", {}).get("period"),
                        "region": ad.get("region_name"),
                        "parent_region": ad.get("region_parent_name"),
                        "photo_count": len(ad.get("images", [])),
                        "details_text": ad.get("details"),
                        "url": f"https://jiji.com.et{ad.get('url', '')}",
                    }
                    row.update(attrs)
                    all_rows.append(row)

                if page % 10 == 0:
                    print(f"[{slug}] Page {page} (+{new_in_page} new) | Total unique: {len(all_rows)}")

                page += 1
                time.sleep(random.uniform(1.0, 1.8))

            except Exception as e:
                print(f"[{slug}] Error on page {page}: {e} — sleeping 10s...")
                time.sleep(10)
                break

        redact_frame(pd.DataFrame(all_rows)).to_csv(DATA_FILE, index=False, encoding="utf-8-sig")
        print(f"=== Saved checkpoint after {slug}: {len(all_rows)} total unique rows ===")

    print(f"\nDone! Final total: {len(all_rows)} rows saved to {DATA_FILE}")

if __name__ == "__main__":
    scrape_remaining()
