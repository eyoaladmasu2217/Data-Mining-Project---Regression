"""
Remove personal contact details (phone numbers) from scraped Jiji listings.

Why: sellers often write their phone number in the listing description (and a
few in the title). The analysis never needs them, and they must not be published
in the repository. Run this on any newly scraped file before committing it:

    python redact_contacts.py data/jiji_ethiopia_all_24k.csv            # redact in place
    python redact_contacts.py data/jiji_ethiopia_all_24k.csv --check    # only count, change nothing

01_data_cleaning_preprocessing.ipynb also calls mask_contacts() right after loading
the raw data, so no derived file can contain a phone number even if this step is
forgotten.

What is masked (replaced by "[phone removed]"):
  - Ethiopian mobile numbers: 09xx xxx xxx, 07xx xxx xxx, +251 9xx xxx xxx, 2519xxxxxxxx
    (spaces or dashes allowed between digits)
  - Addis Ababa landlines: 011 xxx xxxx, +251 11 xxx xxxx
A number must start with 0, 251 or +251, so prices and floor areas are never touched.
"""
import re
import sys

import pandas as pd

PHONE_PATTERN = re.compile(
    r"(?<![\d+])(?<!\d\.)"             # not inside a longer or decimal number
    r"(?:\+?\s?251[\s\-]?|0)"           # 0, 251 or +251
    r"(?:[79](?:[\s\-]?\d){8}"          # mobile: 9 or 7 + 8 digits
    r"|11(?:[\s\-]?\d){7})"             # Addis landline: 11 + 7 digits
    r"(?!\d)"
)
MASK = "[phone removed]"
TEXT_COLUMNS = ["title", "details_text", "url"]


def mask_contacts(text):
    """Replace every phone number in a string; other values pass through unchanged."""
    if not isinstance(text, str):
        return text
    return PHONE_PATTERN.sub(MASK, text)


def count_contacts(df, columns=TEXT_COLUMNS):
    """Number of rows per column that still contain a phone number."""
    return {c: int(df[c].astype(str).str.contains(PHONE_PATTERN).sum()) for c in columns if c in df.columns}


def redact_frame(df, columns=TEXT_COLUMNS):
    df = df.copy()
    for c in columns:
        if c in df.columns:
            df[c] = df[c].map(mask_contacts)
    return df


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    df = pd.read_csv(path)
    before = count_contacts(df)
    print(f"{path}: rows with a phone number per column: {before}")
    if "--check" in sys.argv:
        sys.exit(1 if any(before.values()) else 0)
    clean = redact_frame(df)
    after = count_contacts(clean)
    assert not any(after.values()), f"phone numbers left: {after}"
    clean.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"Redacted {sum(before.values())} cells; saved {path} ({len(clean):,} rows, columns unchanged)")
