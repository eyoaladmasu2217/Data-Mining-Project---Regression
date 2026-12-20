
import pandas as pd


files = {
    "Bole": "jiji_bole_clean.csv",
    "Yeka": "jiji_yeka_clean.csv"
}

for region, file in files.items():
    df = pd.read_csv(file)

    print(f"\n{'=' * 60}")
    print(f"{region.upper()} - MOST EXPENSIVE LISTINGS")
    print(f"{'=' * 60}")

    df["price_per_sqm"] = df["price_etb"] / df["area_sqm"]

    print(
        df.nlargest(15, "price_etb")[
            ["title", "price_etb", "area_sqm",
             "bedrooms", "bathrooms", "price_per_sqm"]
        ].to_string(index=False)
    )

    print(f"\n{'=' * 60}")
    print(f"{region.upper()} - CHEAPEST LISTINGS")
    print(f"{'=' * 60}")

    print(
        df.nsmallest(10, "price_etb")[
            ["title", "price_etb", "area_sqm",
             "bedrooms", "bathrooms", "price_per_sqm"]
        ].to_string(index=False)
    )

for region, file in files.items():
    df = pd.read_csv(file)

    df["price_per_sqm"] = df["price_etb"] / df["area_sqm"]

    suspicious = df[
        (df["price_per_sqm"] < 20000) |
        (df["price_per_sqm"] > 800000) |
        (df["area_sqm"] > 400) |
        df["title"].str.contains(
            r"\bhouse\b|farm house",
            case=False,
            na=False
        )
    ]

    print(f"\n{'=' * 60}")
    print(f"{region.upper()} - SUSPICIOUS LISTINGS")
    print(f"{'=' * 60}")

    print(
        suspicious[
            [
                "title",
                "price_etb",
                "area_sqm",
                "price_per_sqm",
                "url"
            ]
        ].to_string(index=False)
    )