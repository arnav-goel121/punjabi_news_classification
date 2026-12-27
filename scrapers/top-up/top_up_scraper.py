"""
Fetch older pages of ABP Sanjha and Rozana Spokesman for the two categories
that ended up smallest after cleaning: Agriculture and Entertainment.

Both sites:  python scrapers/top-up/top_up_scraper.py
One site:    python scrapers/top-up/top_up_scraper.py abp-sanjha

Starts after the last page the main scrapers read. Writes
data/raw/<site>_<category>_top_up.csv with the same columns.
"""

import importlib
import sys
from pathlib import Path

SCRAPERS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SCRAPERS / "abp-sanjha"), str(SCRAPERS / "rozana-spokesman")]

import pandas as pd
import site_scraper as base

# folder: (module, first new page, last new page)
SITES = {
    "abp-sanjha": ("abp_sanjha_scraper", 16, 21),
    "rozana-spokesman": ("rozana_spokesman_scraper", 31, 42),
}
CATEGORIES = ["Agriculture", "Entertainment"]


def main():
    wanted = sys.argv[1:] or list(SITES)
    for folder in wanted:
        module, first, last = SITES[folder]
        site = importlib.import_module(module).SITE
        robots = base.load_robots(site["base_url"])
        for label in CATEGORIES:
            rows = []
            for page in range(first, last + 1):
                url = site["categories"][label].format(page=page)
                page_rows = base.scrape_category(site, label, url, 1, robots)
                if not page_rows:
                    break
                rows += [{**row, "page_number": page} for row in page_rows]
            if not rows:
                continue
            df = pd.DataFrame(rows, columns=base.COLUMNS)
            df = df.drop_duplicates("article_url").drop_duplicates("headline")
            output = (
                base.OUTPUT_DIR / f"{site['slug']}_{label.lower()}_top_up.csv"
            )
            df.to_csv(output, index=False, encoding="utf-8-sig")
            print(f"{label}: {len(df)} headlines -> {output}")


if __name__ == "__main__":
    main()
