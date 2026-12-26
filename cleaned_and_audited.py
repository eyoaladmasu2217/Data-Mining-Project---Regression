"""Single entry point for the December 2026 analytical cohort."""
from pathlib import Path
import re
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from scipy.sparse.csgraph import connected_components
from redact_contacts import redact_frame, count_contacts

OUT = Path("results")
SOURCE = "jiji_ethiopia_all_24k.csv"
CACHE = "photo_counts_cache.csv"
READY = "model_ready_bole_yeka.csv"
RULES = dict(area_per_room=[15, 150], extra_baths=2, price=[1500000, 500000000],
             unit_price=[40000, 350000])
FEATURES = ["log_area", "bedrooms", "bathrooms", "is_furnished", "is_semi_furnished",
            "photo_count", "mentions_offplan", "mentions_payment", "is_penthouse_duplex",
            "has_title_deed", "mentions_amenity"]
KEEP = ["id", "group_id", "region", "property_type", "price_etb", "log_price",
        "area_sqm", "furnishing", "lister_type", *FEATURES]


def identities(df):
    """Keep uncertain matches together across folds, even across region labels."""
    text = (df.details_text.fillna("").str.lower().str.replace(r"[^\w]+", " ", regex=True)
            .str.strip())
    text = text.where(text.str.len() >= 40, "")
    graph = np.arange(len(df))
    if text.any():
        matrix = TfidfVectorizer(analyzer="char", ngram_range=(3, 4)).fit_transform(text)
        edges = matrix @ matrix.T
        edges.data[edges.data < .90] = 0
        edges.eliminate_zeros()
        graph = connected_components(edges, directed=False)[1]
    ids = df.id.groupby(graph).transform("min")
    specs = ["region", "property_type", "area_sqm", "bedrooms", "bathrooms",
             "furnishing", "price_etb", "description"]
    duplicate = df.assign(description=text).duplicated(specs) & text.ne("")
    return ids, duplicate


def candidates(raw):
    df = raw.replace(["NO DATA", "N/A", "n/a", "None", ""], np.nan)
    assert df.id.is_unique and df.id.notna().all()
    funnel = []

    def record(step):
        funnel.append({"step": step, "rows": len(df),
                       "Bole": int((df["region"] == "Bole").sum()),
                       "Yeka": int((df["region"] == "Yeka").sum())})

    record("0. Raw scrape (all of Ethiopia)")

    df["text_blob"] = (df["title"].fillna("") + " " + df["details_text"].fillna("")).str.lower()

    # 2.1 Region
    df = df[df["region"].isin(["Bole", "Yeka"])].copy()
    record("2.1 Bole & Yeka only")

    # 2.2 Sale categories
    df = df[df["slug_category"].isin(["houses-apartments-for-sale", "new-builds"])].copy()
    record("2.2 Sale categories only")

    # 2.3 Rental wording
    RENT_PATTERN = r"for rent|sale\s*/\s*rent|rent\s*/\s*sale|per month|/month|monthly|ይከራያል|ለኪራይ|ኪራይ"
    df = df[~df["text_blob"].str.contains(RENT_PATTERN, regex=True)].copy()
    record("2.3 No rental wording")

    # 2.4 Commercial wording
    COMMERCIAL_PATTERN = r"\b(?:office|shop|store|warehouse|commercial unit)s? for (?:sale|rent)\b|(?:ቢሮ|ሱቅ|መጋዘን) ለሽያጭ"
    df = df[~df["text_blob"].str.contains(COMMERCIAL_PATTERN, regex=True)].copy()
    record("2.4 Residential only")

    # 2.5 Apartments only, using the property type embedded in Jiji's generated title
    TYPE_PATTERN = r"^(?:Furnished |Semi-?[Ff]urnished |Unfurnished |New )*(?:\d+bdrm |Studio )?(.+?) in "
    df["property_type"] = df["title"].str.extract(TYPE_PATTERN, expand=False)


    is_apartment_unit = (df["property_type"].str.contains("apartment", case=False, na=False)
                         | df["property_type"].isin(["Penthouse", "Duplex"]))
    df = df[is_apartment_unit].copy()
    record("2.5 Apartments only")


    df = df[~df.title.str.contains(r"\bstudio\b", case=False, na=False)].copy()
    record("2.6 Exclude studios")
    df["price_etb"] = pd.to_numeric(df["price_etb"], errors="coerce")

    def extract_sqm(row):
        # Structured 'Property size' first, then '<number> sqm / m2 / ካሬ' in the text.
        m = re.search(r"(\d+(?:\.\d+)?)", str(row.get("Property size", "")).replace(",", ""))
        if m:
            return float(m.group(1))
        m = re.search(r"(\d+(?:\.\d+)?)\s*(?:sqm|sq\.m|m²|m2|ካሬ)", row["text_blob"])
        return float(m.group(1)) if m else np.nan

    df["area_sqm"] = df.apply(extract_sqm, axis=1)
    df["bedrooms"] = pd.to_numeric(df["Bedrooms"].astype(str).str.extract(r"(\d+)")[0], errors="coerce")
    df["bathrooms"] = pd.to_numeric(df["Bathrooms"].astype(str).str.extract(r"(\d+)")[0], errors="coerce")
    df["furnishing"] = df["Furnishing"]

    core = ["price_etb", "area_sqm", "bedrooms", "bathrooms", "furnishing"]
    df = df.dropna(subset=core).copy()
    record("3. Core fields present")
    eligible = df.copy()
    df = df[df.price_etb.gt(0)].copy()
    df = df[df["area_sqm"].between(25, 600)].copy()
    record("4.2 Area 25–600 m²")

    df = df[df["bedrooms"].between(1, 6) & (df["bathrooms"] >= 1)
            & (df["bathrooms"] <= df["bedrooms"] + RULES["extra_baths"])].copy()
    record("4.3 Room-count rules")

    df = df[(df["area_sqm"] / df["bedrooms"]).between(*RULES["area_per_room"])].copy()
    record("4.4 15–150 m² per bedroom")

    # 4.6 The description states a total price ("ጠቅላላ ዋጋ 13.2 ሚሊዮን", "total price 9.5 million")
    #     that contradicts the price field by more than 20%: the field is unreliable, so drop the row.
    TOTAL_PATTERN = (r"(?:ጠቅላላ(?: ዋጋ)?|total(?: price)?|full price|ሙሉ ክፍያ)\D{0,25}?(\d+(?:[.,]\d+)?)\s*(?:ሚሊዮን|million|m\b)"
                     r"|(\d+(?:[.,]\d+)?)\s*(?:ሚሊዮን|million)\s*(?:ጠቅላላ|total)")

    def stated_total(text):
        m = re.search(TOTAL_PATTERN, text)
        if not m:
            return np.nan
        return float((m.group(1) or m.group(2)).replace(",", ".")) * 1e6

    total = df["details_text"].fillna("").str.lower().apply(stated_total)
    contradicts = total.notna() & ((df["price_etb"] / total - 1).abs() > 0.20)
    df = df[~contradicts].copy()
    record("4.6 Price consistent with description")

    # 4.7 Private houses and villas that the seller posted as an apartment, duplex or penthouse
    HOUSE_PATTERN = (r"\bvill?a+s?\b|ቪላ|house type|service quarter|ሰርቪስ ቤት"
                     r"|b\s*\+\s*g\s*\+\s*[0-3](?!\d)|ቤ\s*\+\s*ጂ|g\s*\+\s*[0-3](?!\d)")   # G+0 to G+3 = low-rise house
    APARTMENT_WORDS = r"apart|አፓርታ|አፓርትመን|ኣፓርታ|penthouse|ፔንት|condo|ኮንዶ|\bfloor\b|ወለል"
    description = df["details_text"].fillna("").str.lower()
    is_house = df["text_blob"].str.contains(HOUSE_PATTERN, regex=True) & ~description.str.contains(APARTMENT_WORDS, regex=True)
    df = df[~is_house].copy()
    record("4.7 Houses posted as apartments removed")

    # 4.8 Government condominiums (40/60, 20/80 schemes) that the seller posted as an apartment
    CONDO_PATTERN = (r"condominium|condominum|kondominium|ኮንዶሚኒየም|ኮንዶምንየም|ኮንዶሚንየም|ኮንደሚኒየም|ኮንዶ|\bcondo\b"
                     r"|\b(?:20|40)\s*/\s*(?:80|60)\b")
    CONDO_ONLY_MENTIONED = (r"(?:ከ|በ)ኮን[ዶደ]ሚ\w*\s*ዋጋ|condominium price"                     # price comparison
                            r"|(?:behind|behide|near|beside|next to|close to)\s+\w+\s+condomin")   # landmark
    is_condo = (df["text_blob"].str.contains(CONDO_PATTERN, regex=True)
                & ~df["text_blob"].str.contains(CONDO_ONLY_MENTIONED, regex=True))
    description = df["details_text"].fillna("").str.lower()   # rebuilt: rows were removed by rule 4.7
    df = df[~is_condo].copy()
    record("4.8 Condominiums posted as apartments removed")

    df["is_furnished"] = (df["furnishing"] == "Furnished").astype(int)
    df["is_semi_furnished"] = (df["furnishing"] == "Semi-Furnished").astype(int)

    df["lister_type"] = df["Listing by"].fillna("Unknown")
    df["is_penthouse_duplex"] = df["property_type"].isin(["Penthouse", "Duplex"]).astype(int)

    df["mentions_amenity"] = df["text_blob"].str.contains(
        r"generator|genrator|generetor|\blifts?\b|elevator|elevetor|ሊፍ|ጀነሬ|ጄኔሬ|ጀኔሬ|ጄነሬ|ጀኔነ", regex=True).astype(int)
    df["has_title_deed"] = df["text_blob"].str.contains(
        r"ካርታ|ካረታ|\bcarta\b|\bkarta\b|title deed|digital (?:map|title|document|carta|karta|ካርታ)",
        regex=True).astype(int)


    OFFPLAN_PATTERN = (r"under.?construction|off.?plan|በግንባታ ላይ"
                       r"|construction (?:is )?(?:more than |over |above )?\d{1,2} ?%|\b\d{1,2} ?% (?:completed|finished|built)"
                       r"|will be (?:completed|delivered|finished)")
    FINISHED_PATTERN = r"100 ?% (?:finished|completed|የተጠናቀቀ|ያለቀ)|ready for immediate handover"
    df["mentions_offplan"] = (df["text_blob"].str.contains(OFFPLAN_PATTERN, regex=True)
                              & ~df["text_blob"].str.contains(FINISHED_PATTERN, regex=True)).astype(int)
    df["mentions_payment"] = df.text_blob.str.contains(
        r"down ?payment|ቅድመ ክፍያ|ቅድሚያ ክፍያ|ቀድሞ ክፍያ|installments?|payment plan").astype(int)
    df["log_area"] = np.log(df.area_sqm)
    df["log_price"] = np.log(df.price_etb)
    return df.sort_values("id"), eligible, funnel


def cohort(pool, photos, unit=None, mode="strict", price=None):
    unit = unit or RULES["unit_price"]
    price = price or RULES["price"]
    d = pool[pool.price_etb.between(*price) &
             (pool.price_etb / pool.area_sqm).between(*unit)].copy()
    d = d.drop(columns="photo_count", errors="ignore").merge(
        photos.loc[photos.status.eq("ok"), ["id", "photo_count"]], how="left",
        on="id", validate="one_to_one")
    d = d.sort_values(["photo_count", "id"], key=lambda x: x.isna() if x.name == "photo_count" else x)
    d["group_id"], strict = identities(d)
    broad = d.duplicated(["region", "area_sqm", "bedrooms", "price_etb"])
    d["decision"] = np.select([strict, broad], ["repeat", "spec match"], default="retain")
    drop = {"strict": strict, "broad": broad, "none": strict & False}[mode]
    kept = d[~drop].copy()
    clean = kept.dropna(subset="photo_count")[KEEP].copy().reset_index(drop=True)
    assert clean.notna().all().all() and clean.photo_count.mod(1).eq(0).all()
    clean["photo_count"] = clean.photo_count.astype(int)
    return clean, d, kept


def build():
    OUT.mkdir(exist_ok=True)
    raw = redact_frame(pd.read_csv(SOURCE))
    assert not any(count_contacts(raw).values())
    pool, eligible, funnel = candidates(raw)
    photos = pd.read_csv(CACHE)
    assert photos.id.is_unique
    clean, audit, kept = cohort(pool, photos)
    for label, frame in [("5. Price and unit-price bounds", audit), ("6. Conservative deduplication", kept),
                         ("7. Complete photo-linked sample", clean)]:
        funnel.append(dict(step=label, rows=len(frame), **frame.region.value_counts().to_dict()))
    pd.DataFrame(funnel).to_csv(OUT / "funnel.csv", index=False)
    audit[["id", "group_id", "decision"]].to_csv(OUT / "duplicates.csv", index=False)
    selection = kept.assign(photo_linked=kept.photo_count.notna()).groupby(["region","photo_linked"]).agg(
        n=("id","size"), median_price=("price_etb","median"), median_area=("area_sqm","median"),
        furnished_share=("is_furnished","mean"), unknown_share=("lister_type",lambda s:s.eq("Unknown").mean()))
    selection.to_csv(OUT / "selection.csv")
    for name, frame in [(READY, clean), ("jiji_bole_yeka_clean.csv", clean),
                        *[(f"jiji_{r.lower()}_clean.csv", part) for r, part in clean.groupby("region")]]:
        frame.to_csv(name, index=False, encoding="utf-8-sig")
    return clean, pool, eligible, audit


if __name__ == "__main__":
    print(build()[0].region.value_counts())
