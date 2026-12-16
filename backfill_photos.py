import re
import time
import random
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import pandas as pd

CLEAN_FILE = "jiji_bole_yeka_clean.csv"
BOLE_FILE = "jiji_bole_clean.csv"
YEKA_FILE = "jiji_yeka_clean.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://jiji.com.et",
}

GUID_PATTERN = re.compile(r"-([A-Za-z0-9]+)\.html")
MAX_WORKERS = 5
MAX_RETRIES = 4


def extract_guid(url: str) -> str | None:
    if not isinstance(url, str):
        return None
    match = GUID_PATTERN.search(url)
    return match.group(1) if match else None


def fetch_photo_count(idx: int, url_str: str) -> tuple[int, int | None, str]:
    guid = extract_guid(url_str)
    if not guid:
        return idx, None, "no_guid"

    api_url = f"https://jiji.com.et/api_web/v1/item/{guid}"
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = requests.get(api_url, headers=HEADERS, timeout=15)
            if resp.status_code == 200:
                advert = resp.json().get("advert", {})
                images = advert.get("images", [])
                time.sleep(random.uniform(0.15, 0.35))
                return idx, len(images), "ok"
            if resp.status_code == 404:
                time.sleep(random.uniform(0.1, 0.25))
                return idx, -1, "404"
            if resp.status_code == 429:
                wait = 10 * attempt + random.uniform(1, 5)
                print(f"Rate limited (429) on {guid} (attempt {attempt}/{MAX_RETRIES}) — sleeping {wait:.1f}s...")
                time.sleep(wait)
                continue
            return idx, None, f"http_{resp.status_code}"
        except Exception as e:
            if attempt < MAX_RETRIES:
                time.sleep(3 * attempt)
            else:
                return idx, None, f"err:{e}"
    return idx, None, "rate_limited"


def main() -> None:
    df = pd.read_csv(CLEAN_FILE)

    # Treat NaN or legacy -1 sentinel values as missing so they are cleanly fetched
    df["photo_count"] = pd.to_numeric(df["photo_count"], errors="coerce")
    df.loc[df["photo_count"] < 0, "photo_count"] = pd.NA

    missing_mask = df["photo_count"].isna()
    targets = [(idx, row["url"]) for idx, row in df[missing_mask].iterrows()]
    total_missing = len(targets)
    print(f"Fetching photo_count for {total_missing} out of {len(df)} clean Bole/Yeka apartments...")

    if total_missing == 0:
        print("All rows already have photo_count populated.")
    else:
        checked = 0
        populated = 0
        expired = 0
        errors = 0

        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = {
                executor.submit(fetch_photo_count, idx, url): idx
                for idx, url in targets
            }
            for future in as_completed(futures):
                idx, count, status = future.result()
                checked += 1
                if status == "ok" and count is not None:
                    df.at[idx, "photo_count"] = count
                    populated += 1
                elif status == "404":
                    df.at[idx, "photo_count"] = -1
                    expired += 1
                else:
                    errors += 1

                if checked % 100 == 0 or checked == total_missing:
                    print(
                        f"Checked {checked}/{total_missing} | Populated: {populated} | "
                        f"Expired (404): {expired} | Errors: {errors}"
                    )
                    df.to_csv(CLEAN_FILE, index=False, encoding="utf-8-sig")

    # Convert -1 (expired/deleted ads) back to NaN before final save
    df["photo_count"] = df["photo_count"].replace(-1, pd.NA)

    df.to_csv(CLEAN_FILE, index=False, encoding="utf-8-sig")
    df[df["region"] == "Bole"].to_csv(BOLE_FILE, index=False, encoding="utf-8-sig")
    df[df["region"] == "Yeka"].to_csv(YEKA_FILE, index=False, encoding="utf-8-sig")

    valid = df["photo_count"].notna().sum()
    print(f"\nDone! Populated photo_count for {valid} / {len(df)} clean rows.")
    print(f"Saved synced datasets to {CLEAN_FILE}, {BOLE_FILE}, and {YEKA_FILE}.")


if __name__ == "__main__":
    main()
