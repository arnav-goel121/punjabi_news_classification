"""
Shared category scraper for additional Punjabi news websites.

Follows the Punjabi Tribune scrapers: JSON-LD ItemList first, then a
fallback to links in the page HTML. Writes the same CSV columns, one file per
site and category: data/raw/<site>_<category>.csv

A site file supplies its name, base URL, category page URLs and a pattern
that recognises article URLs, then calls run_site(). It can also supply:

  fetch(url)            for pages that are not a plain GET, e.g. "load more"
  keep(headline, url, label)   to drop off-topic rows from topic pages
"""

import json
import logging
import re
import sys
import time
from html import unescape
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup

REQUEST_DELAY = 2
OUTPUT_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"
COLUMNS = [
    "headline", "article_url", "source_website", "source_category",
    "article_url_section", "target_label", "language_format",
    "page_number", "category_page_url", "scraped_at",
]
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; PunjabiNewsResearchScraper/1.0)",
    "Accept-Language": "pa-IN,pa;q=0.9,en;q=0.8",
}

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s"
)
session = requests.Session()
session.headers.update(HEADERS)


def clean(text):
    return re.sub(r"\s+", " ", unescape(str(text or ""))).strip()


def is_gurmukhi(text):
    """True when at least 30% of the letters are Gurmukhi."""
    letters = [c for c in text if c.isalpha()]
    gurmukhi = [c for c in letters if "\u0a00" <= c <= "\u0a7f"]
    return bool(letters) and len(gurmukhi) / len(letters) >= 0.3


def find_item_lists(data):
    found = []
    if isinstance(data, dict):
        types = data.get("@type", [])
        if "ItemList" in ([types] if isinstance(types, str) else types):
            found.append(data)
        for value in data.values():
            found.extend(find_item_lists(value))
    elif isinstance(data, list):
        for item in data:
            found.extend(find_item_lists(item))
    return found


def extract_json_ld(soup):
    pairs = []
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "", strict=False)
        except json.JSONDecodeError:
            continue
        for item_list in find_item_lists(data):
            for element in item_list.get("itemListElement", []):
                if not isinstance(element, dict):
                    continue
                item = element.get("item")
                item = item if isinstance(item, dict) else {}
                pairs.append((
                    element.get("name") or item.get("name")
                    or item.get("headline"),
                    element.get("url") or item.get("url"),
                ))
    return pairs


def extract_links(soup, selector, title_selector=None):
    pairs = []
    for a in soup.select(selector):
        # Use the headline element alone when the site has one. The link can
        # also contain a category badge, which would leak the label.
        title = a.select_one(title_selector) if title_selector else a
        if title:
            pairs.append((title.get_text(" "), a.get("href")))
    return pairs


def extract_articles(html, page_url, article_pattern, selector="a[href]",
                     title_selector=None):
    """Return {url: headline}, keeping the longest headline for each URL."""
    soup = BeautifulSoup(html, "lxml")
    for pairs in (
        extract_json_ld(soup),
        extract_links(soup, selector, title_selector),
    ):
        articles = {}
        for headline, href in pairs:
            headline = clean(headline)
            url = urljoin(page_url, str(href or "")).split("#")[0]
            if not href or not re.search(article_pattern, url):
                continue
            if len(headline) < 15 or not is_gurmukhi(headline):
                continue
            if len(headline) > len(articles.get(url, "")):
                articles[url] = headline
        if articles:
            return articles
    return {}


def fetch_page(url, post_json=None):
    """GET a page, or POST a JSON body when post_json is given."""
    logging.info("Fetching: %s %s", url, post_json or "")
    try:
        if post_json is None:
            response = session.get(url, timeout=30)
        else:
            response = session.post(url, json=post_json, timeout=30)
        if response.status_code == 404:
            return ""  # past the last page
        response.raise_for_status()
        return response.text
    except requests.RequestException as error:
        logging.error("Request failed: %s", error)
        return None
    finally:
        time.sleep(REQUEST_DELAY)


def load_robots(base_url):
    """
    Return the Disallow patterns that apply to every crawler.

    Python's own robots parser ignores wildcards such as *-page*, which
    some of these sites use to block their paginated pages.
    """
    text = fetch_page(urljoin(base_url, "/robots.txt"))
    if text is None:
        raise SystemExit(f"Could not read robots.txt for {base_url}")
    rules, applies = [], False
    for line in text.splitlines():
        key, _, value = line.split("#")[0].partition(":")
        key, value = key.strip().lower(), value.strip()
        if key == "user-agent":
            applies = value == "*"
        elif key == "disallow" and applies and value:
            rules.append(value)
    return rules


def is_allowed(url, rules):
    parsed = urlparse(url)
    path = parsed.path + (f"?{parsed.query}" if parsed.query else "")
    for rule in rules:
        pattern = re.escape(rule).replace(r"\*", ".*")
        if pattern.endswith(r"\$"):
            pattern = pattern[:-2] + "$"
        if re.match(pattern, path):
            return False
    return True


def get_url_section(url):
    """First meaningful URL segment, e.g. business. Metadata only."""
    parts = [
        p for p in urlparse(url).path.split("/")
        if p and p not in {"news", "photo-gallery"}
    ]
    if not parts:
        return "unknown"
    return parts[0] if len(parts) > 1 else parts[0].split("-")[0]


def scrape_category(site, label, page_template, total_pages, robots):
    rows, seen = [], set()
    for page in range(1, total_pages + 1):
        page_url = page_template.format(page=page)
        if not is_allowed(page_url, robots):
            logging.warning("robots.txt disallows %s", page_url)
            break
        html = site.get("fetch", fetch_page)(page_url)
        if html is None:
            continue  # request failed, try the next page
        if not html:
            break  # a "load more" call returns nothing after the last story
        articles = extract_articles(
            html, page_url, site["article_pattern"],
            site.get("selector", "a[href]"), site.get("title_selector"),
        )
        found = len(articles)
        new = {u: h for u, h in articles.items() if u not in seen}
        logging.info("%s | Page %s | New headlines: %s", label, page, len(new))
        if not new:
            break  # past the last page, or the site repeats page 1
        seen.update(new)
        keep = site.get("keep")
        if keep:
            new = {u: h for u, h in new.items() if keep(h, u, label)}
            logging.info("%s | Kept %s of %s", label, len(new), found)
        for url, headline in new.items():
            rows.append({
                "headline": headline,
                "article_url": url,
                "source_website": site["name"],
                "source_category": label,
                "article_url_section": get_url_section(url),
                "target_label": label,
                "language_format": "Gurmukhi",
                "page_number": page,
                "category_page_url": page_url,
                "scraped_at": datetime.now(timezone.utc).isoformat(),
            })
    return rows


def save_category(site, label, rows):
    if not rows:
        logging.warning("No articles collected for %s", label)
        return
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows, columns=COLUMNS)
    df = df.drop_duplicates("article_url").drop_duplicates("headline")
    output = OUTPUT_DIR / f"{site['slug']}_{label.lower()}.csv"
    df.to_csv(output, index=False, encoding="utf-8-sig")
    print(f"{label}: {len(df)} unique headlines -> {output}")


def run_site(site, total_pages=10):
    """
    Scrape every category, or only those named on the command line.

    A category can have one page template or a list of them.
    """
    wanted = [name.lower() for name in sys.argv[1:]]
    robots = load_robots(site["base_url"])
    for label, templates in site["categories"].items():
        if wanted and label.lower() not in wanted:
            continue
        rows = []
        for template in [templates] if isinstance(templates, str) else templates:
            rows += scrape_category(site, label, template, total_pages, robots)
        save_category(site, label, rows)
