import os
import time
import random
import requests
import pandas as pd

from redact_contacts import redact_frame  # never save sellers' phone numbers

API_URL = "https://jiji.com.et" + "/api_web/v1/listing"
OUT_FILE = "data/jiji_ethiopia_all_24k.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://jiji.com.et/real-estate",
}

PROPERTY_SLUGS = [
    "houses-apartments-for-sale",
    "houses-apartments-for-rent",
    "new-builds",
    "land-and-plots-for-sale",
    "land-and-plots-for-rent",
    "commercial-property-for-sale",
    "commercial-property-for-rent",
    "short-let",
    "event-centers-venues-and-workstations",
]

PRICE_RANGES = [
    (0, 66000),
    (66001, 1100000),
    (1100001, 10000000),
    (10000001, 21000000),
    (21000001, 50000000),
    (50000001, 93000000),
    (93000001, None),
]

def scrape_resume():
    if os.path.exists(OUT_FILE):
        existing_df = pd.read_csv(OUT_FILE)
        all_rows = existing_df.to_dict(orient="records")
        seen_ids = set(existing_df["id"].dropna().astype(int))
        print(f"Resuming with {len(all_rows)} existing rows.")
    else:
        all_rows = []
        seen_ids = set()

    session = requests.Session()
    session.headers.update(HEADERS)

    for slug in PROPERTY_SLUGS:
        for p_min, p_max in PRICE_RANGES:
            page = 1
            while True:
                params = {
                    "slug": slug,
                    "page": page,
                    "filter_attr_price__min": p_min,
                    "webp": "true",
                }
                if p_max is not None:
                    params["filter_attr_price__max"] = p_max

                try:
                    resp = session.get(API_URL, params=params, timeout=25)

                    if resp.status_code == 429:
                        print(f"[{slug}] Rate limited (429). Sleeping 30s...")
                        time.sleep(30)
                        continue
                    if resp.status_code != 200:
                        print(f"[{slug} | {p_min}-{p_max}] HTTP {resp.status_code} on page {page}")
                        break

                    data = resp.json()
                    adverts = data.get("adverts_list", {}).get("adverts", [])

                    # Stop only when Jiji actually returns 0 listings
                    if not adverts:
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
                            "details_text": ad.get("details"),
                            "url": f"https://jiji.com.et{ad.get('url', '')}",
                        }
                        row.update(attrs)
                        all_rows.append(row)

                    if page % 10 == 0:
                        print(f"[{slug} | {p_min}-{p_max}] Page {page} (+{new_in_page} new) | Total unique: {len(all_rows)}")

                    page += 1
                    time.sleep(random.uniform(1.2, 2.2))

                except Exception as e:
                    print(f"[{slug}] Error on page {page}: {e} — sleeping 10s...")
                    time.sleep(10)
                    break

            redact_frame(pd.DataFrame(all_rows)).to_csv(OUT_FILE, index=False, encoding="utf-8-sig")

        print(f"=== Finished {slug} | Total unique rows: {len(all_rows)} ===")

if __name__ == "__main__":
    scrape_resume()
