"""Optional collection for additional categories. Keeps the study snapshot untouched."""
from scrape_all_jiji_properties import scrape_resume, PROPERTY_SLUGS

if __name__ == "__main__":
    scrape_resume([s for s in PROPERTY_SLUGS if s != "houses-apartments-for-sale"] + ["real-estate"])
