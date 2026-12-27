"""
ABP Sanjha politics scraper. Run: python scrapers/abp_sanjha_politics_scraper.py

The site's own politics section is mostly video titles ending in tags such as
"| Abp Sanjha", so this reads its political topic pages and skips videos.
All topics go into one file, data/raw/abp_sanjha_politics.csv.
"""

from site_scraper import run_site

BASE_URL = "https://punjabi.abplive.com"

TOPICS = [
    "punjab-politics", "punjab-election", "aam-aadmi-party",
    "congress", "bjp", "shiromani-akali-dal",
]

SITE = {
    "name": "ABP Sanjha",
    "slug": "abp_sanjha",
    "base_url": BASE_URL,
    "categories": {
        "Politics": [f"{BASE_URL}/topic/{t}/page-{{page}}" for t in TOPICS],
    },
    "article_pattern": (
        r"^https://punjabi\.abplive\.com/(?!videos/|short-videos/).+-\d{5,}$"
    ),
    "selector": ".search-cat a[href]",
    "title_selector": ".story-title",
}

if __name__ == "__main__":
    # About 12 stories a page for each topic.
    run_site(SITE, total_pages=7)
