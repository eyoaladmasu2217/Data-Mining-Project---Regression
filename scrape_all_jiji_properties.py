import time
import requests
import pandas as pd

API_URL = "https://jiji.com.et"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json",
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

# Price buckets matching Jiji's sidebar filters so no query exceeds the 100-page limit
PRICE_RANGES = [
    (0, 66000),
    (66001, 1100000),
    (1100001, 10000000),
    (10000001, 21000000),
    (21000001, 50000000),
    (50000001, 93000000),
    (93000001, None),
]

def scrape_all_24k():
    all_rows = []
    seen_ids = set()

    for slug in PROPERTY_SLUGS:
        for p_min, p_max in PRICE_RANGES:
            page = 1
            while True:
                params = {
                    "slug": slug,
                    "page": page,
                    "price_min": p_min,
                    "webp": "true",
                }
                if p_max is not None:
                    params["price_max"] = p_max

                try:
                    resp = requests.get(API_URL, params=params, headers=HEADERS, timeout=20)
                    if resp.status_code != 200:
                        print(f"[{slug} | {p_min}-{p_max}] HTTP {resp.status_code} at page {page}")
                        break

                    data = resp.json()
                    adverts_block = data.get("adverts_list", {})
                    adverts = adverts_block.get("adverts", [])

                    if not adverts:
                        break

                    for ad in adverts:
                        ad_id = ad.get("id")
                        if ad_id in seen_ids:
                            continue
                        seen_ids.add(ad_id)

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

                    if page % 10 == 0 or not adverts_block.get("next_url"):
                        print(f"[{slug} | {p_min}-{p_max}] Page {page} | Total unique: {len(all_rows)}")

                    if not adverts_block.get("next_url"):
                        break

                    page += 1
                    time.sleep(1.2)

                except Exception as e:
                    print(f"Error on {slug} page {page}: {e}")
                    time.sleep(5)
                    break

    df = pd.DataFrame(all_rows)
    df.to_csv("jiji_ethiopia_all_24k.csv", index=False, encoding="utf-8-sig")
    print(f"\nFinished! Saved {len(df)} unique listings to jiji_ethiopia_all_24k.csv")

if __name__ == "__main__":
    scrape_all_24k()
