"""Shared rules and command-line entry point for Notebook 01. Importing this file never writes data."""
from pathlib import Path
import re

import numpy as np
import pandas as pd


def normalise_text(series):
    """Return a matching copy. Preserve the original text for traceability."""
    return (series.fillna("").str.normalize("NFC").str.casefold()
            .str.replace(r"\s+", " ", regex=True).str.strip())


def classify_offers(listings):
    """Evaluate the offer and title separately so a landmark cannot supply a unit type."""
    title = normalise_text(listings["title"])
    description = normalise_text(listings["details_text"])
    heading = title.str.split(r"\s+in\s+|\s*\|\s*", n=1, regex=True).str[0]
    unit = heading.str.extract(r"\b(penthouse|duplex|apartment)\b", expand=False)
    unit = unit.mask(heading.str.contains(r"\b(?:house|villa|condo|land|building|block of flats)\b"))
    terms = title + " | " + description

    # Keep investment language ("for rental income") distinct from a rental offer.
    rental = terms.str.contains(
        r"\b(?:for rent|to let|per month|sale\s*(?:/|&|or|and)\s*rent"
        r"|rent\s*(?:/|&|or|and)\s*(?:sale|purchase|buy)|rent for)\b"
        r"|/month\b|\bmonthly rent\b|ይከራያል|ለኪራይ|(?:ቤት|አፓርትመንት) ኪራይ"
    )
    commercial = terms.str.contains(
        r"\b(?:office(?: space)?|shop|store|warehouse|commercial (?:unit|building|space|property))s?"
        r" (?:for (?:sale|rent)|on sale)\b|(?:ቢሮ|ሱቅ|መጋዘን|የንግድ ህንፃ|commercial ህንፃ) (?:ለሽያጭ|ሽያጭ)"
    )
    mentions_business = terms.str.contains(
        r"\b(?:offices?|shops?|warehouses?|commercial|stores?|storerooms?)\b|ቢሮ|ሱቅ|መጋዘን|ንግድ"
    )
    studio = heading.str.contains(r"\bstudio\b")
    return pd.DataFrame({
        "id": listings["id"], "region": listings["region"],
        "unit_type": unit.str.title().fillna("other_or_unclear"),
        "business_wording": mentions_business,
        "decision": np.select(
            [rental, commercial, unit.isna(), studio],
            ["rental_offer", "commercial_offer", "other_or_unclear", "studio"],
            default="candidate"
        )
    })


# Ignore nearby landmarks, but keep unrelated words from elsewhere in the description.
LANDMARK = (r"\b(?:near(?:by)?|beside|behind|behide|next to|close to|opposite) "
            r"(?:(?:the|a) )?(?:[\w-]+ ){0,2}(?:vill?as?|condo(?:minium|minum)?s?)\b")
APARTMENT = r"\bapart(?:ment)?s?\b|አፓርታማ|አፓርትመንት|አፋርትመንት|ኣፓርታ|penthouse|ፔንት|duplex|ዱፕሌክስ"
LOW_RISE = r"\bg\s*\+\s*[0-3](?!\d)|ቤ\s*\+\s*ጂ"
HOUSE = r"\bvill?a+s?\b|ቪላ|house type|private house|service quarter|ሰርቪስ ቤት"
CONDO = (r"condominium|condominum|kondominium|ኮንደሚኒየም|ኮንዶ|\bcondos?\b"
         r"|\b(?:20\s*/\s*80|40\s*/\s*60)\b")


def property_evidence(descriptions, titles):
    """Use the seller's description, without the auto-generated unit label."""
    words = normalise_text(descriptions).str.replace(LANDMARK, " ", regex=True)
    # Keep the seller-supplied part after 'in', excluding the generated heading.
    location = normalise_text(titles).str.extract(r"\bin (.+)", expand=False).fillna("")
    details = location.str.replace(LANDMARK, " ", regex=True) + " | " + words
    comparison = r"(?:condominium|condo) price|[ከበ]ኮን[ዶደ]ሚ\w*\s*ዋጋ"
    details = details.str.replace(comparison, " ", regex=True)
    apartment = words.str.contains(APARTMENT)
    low = details.str.contains(LOW_RISE)
    floor = words.str.contains(r"\bfloors?\b|ወለል")
    house = (details.str.contains(HOUSE) | (low & ~floor)) & ~apartment
    return pd.DataFrame({"house": house, "condo": details.str.contains(CONDO),
                         "low_rise": low, "apartment_wording": apartment})


def text_features(text):
    """Record wording, including separate evidence for payment and completion."""
    words = normalise_text(text)
    amenity = words.str.contains(
        r"(?<![a-z])(?:generators?|genrator|generetor|lifts?|elevators?|elevetor)\b|ሊፍት|ጀነሬ|ጄኔሬ|ጀኔሬ|ጄነሬ|ጀኔነ"
    )
    deed = words.str.contains(
        r"ካርታ|ካረታ|\b(?:carta|karta|title[- ]deed|digital (?:map|title|document|carta|karta))\b"
    )
    payment = words.str.contains(
        r"\b(?:down[- ]?payments?|instal{1,2}ments?|payment plans?)\b|ቅድመ ክፍያ|ቅድሚያ ክፍያ|ቀድሞ ክፍያ"
    )
    construction = words.str.contains(
        r"\b(?:under[- ]construction|off[- ]?plan|will be (?:completed|delivered|finished))\b"
        r"|construction (?:is )?(?:more than |over |above )?\d{1,2}\s*%"
        r"|\b\d{1,2}\s*% (?:completed|finished|built|ግንባታ)|በግንባታ ላይ|ርክክብ"
        r"|ግንባታ\w*\s*ከ?\d{1,2}\s*%|ግንባታ\w*\s*ላይ"
    )
    finished = words.str.contains(
        r"100\s*% (?:finished|completed|የተጠናቀቀ|ያለቀ)|ready for immediate handover"
        r"|\b(?:fully (?:finished|completed)|ready to move in)\b"
    )
    return pd.DataFrame({
        "mentions_amenity": amenity, "has_title_deed": deed,
        "payment_wording": payment, "construction_wording": construction,
        "completion_wording": finished, "mentions_offplan": (payment | construction) & ~finished
    }).astype(int)


def room_counts(series):
    # Keep "3 bedrooms" and numeric 3.0. Never truncate -3 or 2.5 to a valid count.
    values = series.astype("string").str.extract(
        r"^\s*(\d+)(?:\.0+)?(?:\s*(?:bedrooms?|bathrooms?|beds?|baths?|bdrms?))?\s*$",
        flags=re.I, expand=False
    )
    return values.astype(float)

RAW_FIELDS = {
    "id", "region", "title", "details_text", "url", "slug_category", "price_etb",
    "Property size", "Bedrooms", "Bathrooms", "Furnishing", "Listing by", "photo_count"
}
COLUMNS = [
    "id", "region", "url", "title", "property_type", "price_etb", "log_price",
    "area_sqm", "bedrooms", "bathrooms", "furnishing", "is_furnished",
    "is_semi_furnished", "photo_count", "lister_type", "mentions_amenity",
    "has_title_deed", "mentions_offplan", "is_penthouse_duplex"
]


def require_fields(data, required, name):
    missing = sorted(set(required) - set(data.columns))
    if missing:
        raise ValueError(f"{name} is missing these fields: {missing}")


def validate_clean(data):
    """Verify the public 19-column table before writing any of its four copies."""
    from redact_contacts import count_contacts

    if list(data.columns) != COLUMNS or data.empty:
        raise ValueError("Expected the ordered 19-column cleaning output")
    if data.isna().any().any() or not data.id.is_unique:
        raise ValueError("Check missing values and repeated listing IDs")
    numeric = data.drop(columns=["region", "url", "title", "property_type", "furnishing", "lister_type"])
    if not np.isfinite(numeric.to_numpy(dtype=float)).all():
        raise ValueError("Non-finite numeric value")
    whole = data[["id", "bedrooms", "bathrooms", "photo_count"]]
    if (whole % 1 != 0).any().any() or (data.photo_count < 0).any():
        raise ValueError("Invalid count or listing ID")
    if not (data.area_sqm.between(25, 600) & data.price_etb.between(1_500_000, 500_000_000)
            & data.bedrooms.between(1, 6) & data.bathrooms.between(1, data.bedrooms + 2)
            & (data.area_sqm / data.bedrooms).between(15, 150)
            & (data.price_etb / data.area_sqm).between(40_000, 350_000)).all():
        raise ValueError("A row failed the price, area or room checks")
    if not np.allclose(data.log_price, np.log(data.price_etb), rtol=0, atol=1e-10):
        raise ValueError("Unexpected log price")
    labels = {
        "region": {"Bole", "Yeka"},
        "property_type": {"Apartment", "Duplex", "Penthouse"},
        "lister_type": {"Agent", "Owner", "Developer", "Unknown"},
        "furnishing": {"Unfurnished", "Furnished", "Semi-Furnished"}
    }
    for field, allowed in labels.items():
        if not data[field].isin(allowed).all():
            raise ValueError(f"Unexpected category in {field}")
    for field in ["mentions_amenity", "has_title_deed", "mentions_offplan"]:
        if not data[field].isin([0, 1]).all():
            raise ValueError(f"Expected a binary indicator in {field}")
    for field, expected in {
        "is_penthouse_duplex": data.property_type.isin(["Penthouse", "Duplex"]),
        "is_furnished": data.furnishing.eq("Furnished"),
        "is_semi_furnished": data.furnishing.eq("Semi-Furnished")
    }.items():
        if not data[field].eq(expected.astype(int)).all():
            raise ValueError(f"Incorrect indicator in {field}")
    if any(count_contacts(data).values()):
        raise ValueError("Review unmasked phone information before export")


def export_clean(data, directory="."):
    """Derive both regional files and both combined files from the same validated rows."""
    validate_clean(data)
    if set(data.region) != {"Bole", "Yeka"}:
        raise ValueError("Both sub-cities must be represented")
    for name, subset in {
        "model_ready_bole_yeka.csv": data,
        "jiji_bole_yeka_clean.csv": data,
        "jiji_bole_clean.csv": data[data.region.eq("Bole")],
        "jiji_yeka_clean.csv": data[data.region.eq("Yeka")]
    }.items():
        path = Path(directory) / name
        subset.to_csv(path, index=False, encoding="utf-8-sig")
        pd.testing.assert_frame_equal(pd.read_csv(path), subset.reset_index(drop=True),
                                      check_dtype=False, rtol=0, atol=1e-10)
        print(f"{name}   {len(subset):,} rows × {len(subset.columns)} columns")


def main():
    """Rebuild the cleaning exports using exactly the steps in Notebook 01."""
    import os
    import sys
    import nbformat
    from nbclient import NotebookClient

    root = Path(__file__).resolve().parent
    os.environ["MPLBACKEND"] = "module://matplotlib_inline.backend_inline"
    book = nbformat.read(root / "01_data_cleaning_preprocessing.ipynb", as_version=4)
    client = NotebookClient(book, kernel_name="python3", timeout=240)
    client.km = client.create_kernel_manager()
    client.km.kernel_spec.argv[0] = sys.executable
    client.execute(cwd=str(root))
    print("Notebook 01 completed. See model_ready_bole_yeka.csv and results/cleaning_funnel.csv.")


if __name__ == "__main__":
    main()
