import os
import time
import random
import requests
import pandas as pd

from redact_contacts import redact_frame  # never save sellers' phone numbers

API_URL = "https://jiji.com.et" + "/api_web/v1/listing"
from pathlib import Path
from datetime import datetime, timezone
import json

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


def fetch(session, params):
    for attempt in range(4):
        try:
            response = session.get(API_URL, params=params, timeout=25)
            response.raise_for_status()
            ads = response.json()["adverts_list"]["adverts"]
            if not isinstance(ads, list) or any(not ad.get("id") for ad in ads):
                raise ValueError("Invalid advertisement page")
            return ads
        except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError):
            if attempt == 3:
                raise
            time.sleep(30 * (attempt + 1))


def scrape_resume(slugs=PROPERTY_SLUGS):
    """Optional independent run. Never replace the December source."""
    root = Path("private") / datetime.now(timezone.utc).strftime("collection_%Y%m%dT%H%M%S%f")
    root.mkdir(parents=True)
    rows = {}
    errors = []
    with requests.Session() as session, (root/"pages.jsonl").open("w") as log:
        session.headers.update(HEADERS)
        for slug in slugs:
            for lo, hi in PRICE_RANGES:
                seen = set()
                page = 1
                while True:
                    params = dict(slug=slug, page=page, filter_attr_price__min=lo, webp="true")
                    if hi is not None:
                        params["filter_attr_price__max"] = hi
                    try:
                        ads = fetch(session, params)
                        signature = tuple(sorted(ad["id"] for ad in ads))
                        if signature in seen:
                            raise ValueError("Repeated page")
                        seen.add(signature)
                        now = datetime.now(timezone.utc).isoformat()
                        for ad in ads:
                            price = ad.get("price_obj") or {}
                            attrs = {v.get("name"): v.get("value") for v in ad.get("attrs") or []
                                     if v.get("name") in {"Bedrooms","Bathrooms","Furnishing","Property size","Listing by","Square meters"}}
                            rows[ad["id"]] = dict(id=ad["id"], collected_utc=now, slug_category=slug,
                                category_name=ad.get("category_name"), title=ad.get("title"),
                                price_etb=price.get("value"), price_period=price.get("period"),
                                region=ad.get("region_name"), parent_region=ad.get("region_parent_name"),
                                details_text=ad.get("details"), url="https://jiji.com.et"+(ad.get("url") or "").split("?")[0],
                                **attrs)
                        print(json.dumps(dict(**params, count=len(ads), status="ok" if ads else "end")),file=log,flush=True)
                    except (ValueError, TypeError, AttributeError, KeyError, requests.RequestException) as exc:
                        errors.append(params)
                        print(json.dumps(dict(**params, status=type(exc).__name__)),file=log,flush=True)
                        break
                    if not ads:
                        break
                    if page % 10 == 0:
                        checkpoint(root, rows)
                    page += 1
                    time.sleep(random.uniform(1.2, 2.2))
                checkpoint(root, rows)
    if errors:
        raise RuntimeError(f"{len(errors)} incomplete brackets. Inspect {root / 'pages.jsonl'}")
    print(root)


def checkpoint(root, rows):
    if rows:
        temp = root / "snapshot.tmp"
        redact_frame(pd.DataFrame(rows.values())).to_csv(temp,index=False,encoding="utf-8-sig")
        temp.replace(root/"snapshot.csv")


if __name__ == "__main__":
    scrape_resume()
