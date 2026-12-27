"""
Rozana Spokesman (www.rozanaspokesman.in, Punjabi edition) scraper.

All categories:   python scrapers/rozana_spokesman_scraper.py
Some categories:  python scrapers/rozana_spokesman_scraper.py politics
"""

from site_scraper import run_site

BASE_URL = "https://www.rozanaspokesman.in"

SITE = {
    "name": "Rozana Spokesman",
    "slug": "rozana_spokesman",
    "base_url": BASE_URL,
    "categories": {
        "Agriculture": BASE_URL + "/farming?pg={page}",
        "Sports": BASE_URL + "/news/sports?pg={page}",
        "Business": BASE_URL + "/news/business?pg={page}",
        "Entertainment": BASE_URL + "/entertainment?pg={page}",
        "Politics": BASE_URL + "/news/politics?pg={page}",
    },
    # Article URLs hold a ddmmyy date: /news/business/241226/slug.html
    "article_pattern": (
        r"^https://www\.rozanaspokesman\.in/(?!opinion/|videos/).+/\d{6}/.+\.html$"
    ),
    # The three story card layouts. This leaves out the site-wide ticker.
    "selector": (
        ".heading-text a[href], .heading-text2 a[href], "
        ".topStories a.opinion-news-headline[href]"
    ),
    "title_selector": ".headline-para, .trend-headline-col",
}

if __name__ == "__main__":
    # About 10 stories a page, so 30 pages is close to 300 per category.
    run_site(SITE, total_pages=30)
