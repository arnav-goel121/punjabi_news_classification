"""
ABP Sanjha (punjabi.abplive.com) scraper.

All categories:   python scrapers/abp_sanjha_scraper.py
Some categories:  python scrapers/abp_sanjha_scraper.py business sports
"""

from site_scraper import run_site

BASE_URL = "https://punjabi.abplive.com"

SITE = {
    "name": "ABP Sanjha",
    "slug": "abp_sanjha",
    "base_url": BASE_URL,
    "categories": {
        "Agriculture": BASE_URL + "/news/agriculture/page-{page}",
        "Sports": BASE_URL + "/sports/page-{page}",
        "Business": BASE_URL + "/business/page-{page}",
        "Entertainment": BASE_URL + "/entertainment/page-{page}",
    },
    # Article URLs end in a numeric id.
    "article_pattern": r"^https://punjabi\.abplive\.com/.+-\d{5,}$",
    # Main listing only, so sidebar stories from other sections are left out.
    "selector": "section.categoty-top-story a[href]",
    "title_selector": ".story-title, .__hero_news_title",
}

if __name__ == "__main__":
    # About 21 stories a page, so 15 pages is close to 300 per category.
    run_site(SITE, total_pages=15)
