"""
Look up the true photo count of Jiji listings.

Each saved photo count comes from the matching advertisement in listing-page
Nuxt state. The December study uses the supplied cache directly.
Optional input is a CSV containing id and url. Use --retry to refresh outstanding entries.
Output: photo_counts_cache.csv -> id, photo_count, status   (appended, resumable)
        status = ok | removed (404/410, ad taken down) | not_found_in_page | http_<code> | failed
The cleaning notebook merges the cache into the dataset.

Usage:
  python backfill_photos.py                          # uses photo_candidates.csv
  python backfill_photos.py some_listings.csv
  python backfill_photos.py some_listings.csv --test 5   # print 5 lookups, save nothing
"""
import json
import os
import random
import re
import sys
import time

import pandas as pd
import requests

CACHE_FILE = "photo_counts_cache.csv"
NUXT_RE = re.compile(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', re.S)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}


def extract_photo_count(html: str, ad_id: int):
    """Return count_images for the advert whose id == ad_id, or None."""
    m = NUXT_RE.search(html)
    if not m:
        return None
    arr = json.loads(m.group(1))  # Nuxt "devalue" format: flat array, dicts hold indices
    for obj in arr:
        if isinstance(obj, dict) and "count_images" in obj and "id" in obj:
            if arr[obj["id"]] == ad_id:
                count = arr[obj["count_images"]]
                if isinstance(count, int):
                    return count
                images = arr[obj["images"]] if "images" in obj else None
                return len(images) if isinstance(images, list) else None
    return None


def load_cache() -> dict:
    if os.path.exists(CACHE_FILE):
        c = pd.read_csv(CACHE_FILE)
        return {int(r.id): (r.photo_count, r.status) for r in c.itertuples()}
    return {}


def save_cache(cache: dict):
    pd.DataFrame(
        [(k, v[0], v[1]) for k, v in cache.items()], columns=["id", "photo_count", "status"]
    ).to_csv(CACHE_FILE + ".tmp", index=False)
    os.replace(CACHE_FILE + ".tmp", CACHE_FILE)


def lookup(session, ad_id: int, url: str):
    for attempt in range(3):
        try:
            resp = session.get(url.split("?")[0], timeout=20)
            if resp.status_code == 429:
                print("  429 rate-limited, sleeping 60s")
                time.sleep(60)
                continue
            if resp.status_code in (404, 410):
                return None, "removed"
            if resp.status_code == 200:
                pc = extract_photo_count(resp.text, ad_id)
                return pc, ("ok" if pc is not None else "not_found_in_page")
            return None, f"http_{resp.status_code}"
        except Exception as e:
            print(f"  error on {ad_id}: {e} (retry {attempt + 1}/3)")
            time.sleep(5)
    return None, "failed"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    input_file = args[0] if args and not args[0].isdigit() else "photo_candidates.csv"
    test_n = int(sys.argv[sys.argv.index("--test") + 1]) if "--test" in sys.argv else None

    listings = pd.read_csv(input_file)
    cache = load_cache()
    done = [k for k, (_, status) in cache.items() if status == "ok" or "--retry" not in sys.argv]
    todo = listings.head(test_n) if test_n else listings[~listings["id"].isin(done)]
    print(f"{len(listings)} listings in {input_file} | {len(cache)} already cached | fetching {len(todo)}")

    session = requests.Session()
    session.headers.update(HEADERS)

    for n, row in enumerate(todo.itertuples(), 1):
        result = lookup(session, int(row.id), row.url)
        if test_n:
            print(f"  id={row.id} -> {result}")
        else:
            cache[int(row.id)] = result
            if n % 50 == 0:
                ok = sum(1 for v in cache.values() if v[1] == "ok")
                print(f"  {n}/{len(todo)} done | ok in cache: {ok} | checkpoint saved", flush=True)
                save_cache(cache)
        time.sleep(random.uniform(1.0, 2.0))  # be polite to the site

    if not test_n:
        save_cache(cache)
        status = pd.read_csv(CACHE_FILE)["status"].value_counts()
        print("\nCache status summary:\n", status.to_string())


if __name__ == "__main__":
    main()
