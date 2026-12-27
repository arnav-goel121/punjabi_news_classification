"""
Jagbani (jagbani.punjabkesari.in) scraper.

All categories:   python scrapers/jagbani/jagbani_scraper.py
Some categories:  python scrapers/jagbani/jagbani_scraper.py politics

Section pages load older stories through the site's own "Load More" call.
There is no politics section, so politics comes from the site's search pages.
"""

import json
import re
from html import escape
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup

from site_scraper import fetch_page, run_site

# Topic and search pages also return crime, weather and accident stories, so a
# politics row must mention a party, leader, election, legislature or
# government in its headline.
POLITICS = re.compile(
    "ਸਿਆਸ|ਸਿਆਸੀ|ਰਾਜਨੀਤ|ਚੋਣ|ਵੋਟ|ਉਮੀਦਵਾਰ|ਗੱਠਜੋੜ|ਗਠਜੋੜ|ਭਾਜਪਾ|ਕਾਂਗਰਸ|ਅਕਾਲੀ|"
    "‘ਆਪ’|'ਆਪ'|ਆਮ ਆਦਮੀ ਪਾਰਟੀ|ਬਸਪਾ|ਸੰਸਦ|ਸਾਂਸਦ|ਲੋਕ ਸਭਾ|ਰਾਜ ਸਭਾ|ਵਿਧਾਨ ਸਭਾ|"
    "ਵਿਧਾਇਕ|ਮੁੱਖ ਮੰਤਰੀ|ਪ੍ਰਧਾਨ ਮੰਤਰੀ|ਮੰਤਰੀ|ਕੈਬਨਿਟ|ਵਿਰੋਧੀ ਧਿਰ|ਰਾਜਪਾਲ|"
    "ਰਾਸ਼ਟਰਪਤੀ|ਮੋਦੀ|ਅਮਿਤ ਸ਼ਾਹ|ਰਾਹੁਲ ਗਾਂਧੀ|ਖੜਗੇ|ਕੇਜਰੀਵਾਲ|ਭਗਵੰਤ ਮਾਨ|ਬਾਦਲ|"
    "ਮਜੀਠੀਆ|ਵੜਿੰਗ|ਬਾਜਵਾ|ਚੰਨੀ|ਜਾਖੜ|ਬਿੱਟੂ|ਮਮਤਾ|ਯੋਗੀ|"
    r"\b(?:BJP|AAP|SAD|Congress|MLA|MP|PM|CM|Election|Parliament)\b"
)

BASE_URL = "https://jagbani.punjabkesari.in"
SECTION = BASE_URL + "/section.aspx/loadmore_section_news"
SEARCH = BASE_URL + "/search.aspx/get_searched_data"

SEARCH_TERMS = [
    # National first, because the earlier politics data is mostly Punjab.
    "parliament", "lok sabha", "rajya sabha", "rahul gandhi", "modi",
    "amit shah", "kharge", "mamata", "minister", "cabinet", "governor",
    "bjp", "congress", "kejriwal", "aap", "bhagwant mann", "akali",
    "sukhbir", "warring", "vidhan sabha", "election", "elections", "mla",
]


def fetch(url):
    """Turn our ?cat= or ?q= address into the site's Load More request."""
    query = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
    page = int(query["page"])
    if "cat" in query:
        text = fetch_page(SECTION, {
            "cat_id": query["cat"], "pageno": page,
            "page_size": 18, "type": "",
        })
    else:
        text = fetch_page(SEARCH, {
            "search": query["q"], "type": "all", "date": 1100,
            "tot_news": 24, "pgno": page,
        })
    if text is None:
        return None
    html = json.loads(text).get("d") or ""
    if "q" in query:
        # Search links wrap the summary and date too, so keep the title only.
        soup = BeautifulSoup(html, "lxml")
        html = "".join(
            f'<li><h3><a href="{escape(a["href"])}">{escape(a.h3.get_text())}'
            "</a></h3></li>"
            for a in soup.select("li a[href*='/news/']") if a.h3
        )
    return html


def keep(headline, url, label):
    if label != "Politics":
        return True
    section = urlparse(url).path.split("/")[1]
    if section in {"sports", "entertainment", "business", "dharm", "health",
                   "life-style", "gadgets", "international"}:
        return False
    return bool(POLITICS.search(headline))


SITE = {
    "name": "Jagbani",
    "slug": "jagbani",
    "base_url": BASE_URL,
    "categories": {
        "Politics": [
            f"{SEARCH}?q={term}&page={{page}}" for term in SEARCH_TERMS
        ],
        "Agriculture": SECTION + "?cat=12&page={page}",
        "Business": SECTION + "?cat=5&page={page}",
        "Entertainment": SECTION + "?cat=6&page={page}",
        "Sports": SECTION + "?cat=4&page={page}",
    },
    # /<section>/news/<slug>-<id>
    "article_pattern": r"^https://jagbani\.punjabkesari\.in/.+/news/.+-\d{6,}$",
    "selector": "li h3 a[href*='/news/']",
    "fetch": fetch,
    "keep": keep,
}

if __name__ == "__main__":
    # 18 stories a page. Agriculture ends at about page 30.
    run_site(SITE, total_pages=32)
