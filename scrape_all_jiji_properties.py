import time
import requests
import pandas as pd

BASE_URL = "https://jiji.com.et"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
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

def scrape_all_properties():
    all_rows = []
    seen_ids = set()

    for slug in PROPERTY_SLUGS:
        page = 1
        print(f"\n--- Scraping category: {slug} ---")

        while True:
            params = {
                "slug": slug,
                "page": page,
                "webp": "true",
            }
            try:
                resp = requests.get(BASE_URL, params=params, headers=HEADERS, timeout=20)
                if resp.status_code != 200:
                    print(f"[{slug}] Stopped at page {page}: HTTP {resp.status_code}")
                    break

                data = resp.json()
                adverts_block = data.get("adverts_list", {})
                adverts = adverts_block.get("adverts", [])

                if not adverts:
                    print(f"[{slug}] Finished at page {page} (no more listings).")
                    break

                for ad in adverts:
                    ad_id = ad.get("id")
                    if ad_id in seen_ids:
                        continue
                    seen_ids.add(ad_id)

                    # Capture EVERY dynamic attribute on the listing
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
                        "is_boosted": ad.get("is_boost"),
                        "url": f"https://jiji.com.et{ad.get('url', '')}",
                    }
                    # Merge all attribute columns (Bedrooms, Bathrooms, Property Size, etc.)
                    row.update(attrs)
                    all_rows.append(row)

                print(f"[{slug}] Page {page} done | Total unique listings: {len(all_rows)}")

                # Stop if Jiji signals there is no next page
                if not adverts_block.get("next_url"):
                    print(f"[{slug}] Reached last page ({page}).")
                    break

                page += 1
                time.sleep(1.5)  # Polite delay so your IP isn't blocked

            except Exception as e:
                print(f"[{slug}] Error on page {page}: {e}")
                time.sleep(5)
                break

    df = pd.DataFrame(all_rows)
    df.to_csv("jiji_all_properties_raw.csv", index=False, encoding="utf-8-sig")
    print(f"\nDone! Saved {len(df)} unique listings to jiji_all_properties_raw.csv")
    return df

if __name__ == "__main__":
    scrape_all_properties()
