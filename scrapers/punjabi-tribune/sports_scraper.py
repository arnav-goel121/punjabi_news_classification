
"""
Punjabi Tribune - Sports Category Scraper

Collects headlines from Sports category pages 1-10.
Extracts JSON-LD ItemList data and saves a CSV.
"""

import json
import time
import logging
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

BASE_URL = "https://www.punjabitribuneonline.com"
CATEGORY_URL = f"{BASE_URL}/news/sports"

TOTAL_PAGES = 10
REQUEST_DELAY = 2

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_ROOT / "data" / "raw"
OUTPUT_FILE = OUTPUT_DIR / "punjabi_tribune_sports.csv"

LABEL = "Sports"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "pa-IN,pa;q=0.9,en;q=0.8",
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

session = requests.Session()
session.headers.update(HEADERS)


# --------------------------------------------------
# 2. FETCH CATEGORY PAGE
# --------------------------------------------------

def fetch_page(page_number):

    url = f"{CATEGORY_URL}/page/{page_number}"

    logging.info("Fetching page %s: %s", page_number, url)

    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()

        if "text/html" not in response.headers.get(
            "Content-Type", ""
        ):
            logging.warning("Page %s did not return HTML.", page_number)
            return None, url

        return response.text, url

    except requests.RequestException as error:
        logging.error(
            "Failed to fetch page %s: %s",
            page_number,
            error
        )
        return None, url


# --------------------------------------------------
# 3. FIND JSON-LD ITEMLIST
# --------------------------------------------------

def find_item_lists(data):

    found = []

    if isinstance(data, dict):

        item_type = data.get("@type", [])

        if isinstance(item_type, str):
            item_type = [item_type]

        if "ItemList" in item_type:
            found.append(data)

        for value in data.values():
            found.extend(find_item_lists(value))

    elif isinstance(data, list):

        for item in data:
            found.extend(find_item_lists(item))

    return found


# --------------------------------------------------
# 4. EXTRACT HEADLINES
# --------------------------------------------------

def extract_from_json_ld(soup):

    articles = []

    for script in soup.find_all(
        "script",
        type="application/ld+json"
    ):

        raw_json = script.string or script.get_text(strip=True)

        if not raw_json:
            continue

        try:
            data = json.loads(raw_json)
        except (json.JSONDecodeError, TypeError):
            continue

        for item_list in find_item_lists(data):

            elements = item_list.get("itemListElement", [])

            for element in elements:

                if not isinstance(element, dict):
                    continue

                item = element.get("item", element)

                if not isinstance(item, dict):
                    continue

                headline = (
                    element.get("name")
                    or item.get("name")
                    or ""
                )

                article_url = (
                    element.get("url")
                    or item.get("url")
                    or ""
                )

                headline = BeautifulSoup(
                    str(headline),
                    "html.parser"
                ).get_text(" ", strip=True)

                if headline and article_url:

                    articles.append({
                        "headline": headline,
                        "article_url": urljoin(
                            BASE_URL,
                            article_url
                        )
                    })

    return articles


# --------------------------------------------------
# 5. FALLBACK HTML EXTRACTION
# --------------------------------------------------

def extract_from_html(soup):

    articles = []

    for card in soup.select("article.card-df"):

        link = card.select_one(".h2-title h2 a")

        if not link:
            continue

        headline = link.get_text(" ", strip=True)

        article_url = urljoin(
            BASE_URL,
            link.get("href", "")
        )

        if headline and article_url:

            articles.append({
                "headline": headline,
                "article_url": article_url
            })

    return articles


# --------------------------------------------------
# 6. VALIDATE URL
# --------------------------------------------------

def is_valid_article_url(url):

    parsed = urlparse(url)

    return (
        parsed.scheme in ("http", "https")
        and parsed.netloc.endswith(
            "punjabitribuneonline.com"
        )
        and parsed.path.startswith("/news/")
    )


def get_article_section(url):
    """
    Record the first URL segment after /news/.
    This is metadata only, not a definitive topic label.
    """

    parts = [
        part for part in urlparse(url).path.split("/")
        if part
    ]

    if len(parts) >= 2 and parts[0] == "news":
        return parts[1]

    return "unknown"


# --------------------------------------------------
# 7. SCRAPE TEN SPORTS PAGES
# --------------------------------------------------

def scrape_sports():

    all_articles = []

    for page_number in range(1, TOTAL_PAGES + 1):

        html, page_url = fetch_page(page_number)

        if not html:
            logging.warning(
                "Skipping page %s.",
                page_number
            )
            time.sleep(REQUEST_DELAY)
            continue

        soup = BeautifulSoup(html, "lxml")

        articles = extract_from_json_ld(soup)

        if not articles:

            logging.warning(
                "JSON-LD missing on page %s. "
                "Trying article-card selectors.",
                page_number
            )

            articles = extract_from_html(soup)

        valid_count = 0

        for article in articles:

            headline = article["headline"].strip()
            article_url = article["article_url"].strip()

            if not headline:
                continue

            if not is_valid_article_url(article_url):
                continue

            all_articles.append({

                "headline": headline,

                "article_url": article_url,

                "source_website": "Punjabi Tribune",

                "source_category": "Sports",

                "article_url_section": get_article_section(
                    article_url
                ),

                "target_label": LABEL,

                "language_format": "Gurmukhi",

                "page_number": page_number,

                "category_page_url": page_url,

                "scraped_at": datetime.now(
                    timezone.utc
                ).isoformat()

            })

            valid_count += 1

        logging.info(
            "Page %s: collected %s valid headlines.",
            page_number,
            valid_count
        )

        time.sleep(REQUEST_DELAY)

    return all_articles


# --------------------------------------------------
# 8. SAVE CSV
# --------------------------------------------------

def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    articles = scrape_sports()

    if not articles:

        logging.error("No Sports headlines collected.")
        return

    df = pd.DataFrame(articles)

    # Remove duplicate URLs.
    df = df.drop_duplicates(
        subset=["article_url"],
        keep="first"
    )

    # Remove duplicate headlines.
    df = df.drop_duplicates(
        subset=["headline"],
        keep="first"
    )

    df = df.reset_index(drop=True)

    df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    print("\n" + "=" * 55)
    print("PUNJABI TRIBUNE SPORTS SCRAPING COMPLETED")
    print("=" * 55)

    print(f"Pages attempted: {TOTAL_PAGES}")
    print(f"Unique headlines: {len(df)}")
    print(f"Assigned label: {LABEL}")
    print(f"Output file: {OUTPUT_FILE}")

    print("\nHeadlines collected per page:")
    print(df.groupby("page_number").size())

    print("\nArticle URL sections:")
    print(df["article_url_section"].value_counts())

    print("\nLabel distribution:")
    print(df["target_label"].value_counts())

    print("\nFirst five headlines:")
    print(
        df[["headline", "target_label"]]
        .head()
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
