
"""
Punjabi Tribune - Agriculture Category Scraper

Collects headlines from Agriculture category pages 1 to 10.
Uses the JSON-LD ItemList embedded in the page HTML.
Saves one CSV with the label Agriculture.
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
CATEGORY_URL = f"{BASE_URL}/news/agriculture"
TOTAL_PAGES = 10
REQUEST_DELAY = 2

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_ROOT / "data" / "raw"
OUTPUT_FILE = OUTPUT_DIR / "punjabi_tribune_agriculture.csv"

LABEL = "Agriculture"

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


# --------------------------------------------------
# 2. CREATE REQUEST SESSION
# --------------------------------------------------

session = requests.Session()
session.headers.update(HEADERS)


# --------------------------------------------------
# 3. FETCH A CATEGORY PAGE
# --------------------------------------------------

def fetch_page(page_number):
    """
    Fetch one Agriculture category page.

    Page URLs follow:
    /news/agriculture/page/1
    /news/agriculture/page/2
    ...
    """

    if page_number == 1:
        url = f"{CATEGORY_URL}/page/1"
    else:
        url = f"{CATEGORY_URL}/page/{page_number}"

    logging.info("Fetching page %s: %s", page_number, url)

    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()

        # Check that the response is actually HTML.
        if "text/html" not in response.headers.get("Content-Type", ""):
            logging.warning("Page %s did not return HTML.", page_number)
            return None, url

        return response.text, url

    except requests.RequestException as error:
        logging.error("Could not fetch page %s: %s", page_number, error)
        return None, url


# --------------------------------------------------
# 4. EXTRACT HEADLINES FROM JSON-LD
# --------------------------------------------------

def find_item_lists(data):
    """
    JSON-LD may contain a dictionary, a list,
    or nested @graph structures.

    This function searches recursively for ItemList.
    """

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


def extract_from_json_ld(soup):
    """Extract headline and article URL pairs from JSON-LD."""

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

        item_lists = find_item_lists(data)

        for item_list in item_lists:

            elements = item_list.get("itemListElement", [])

            for element in elements:

                if not isinstance(element, dict):
                    continue

                # Schema.org ListItem structure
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
                    str(headline), "html.parser"
                ).get_text(" ", strip=True)

                if headline and article_url:
                    articles.append({
                        "headline": headline,
                        "article_url": urljoin(BASE_URL, article_url),
                    })

    return articles


# --------------------------------------------------
# 5. FALLBACK HTML EXTRACTION
# --------------------------------------------------

def extract_from_html(soup):
    """
    Fallback in case JSON-LD is missing on a page.
    Uses the article-card selectors identified earlier.
    """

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
                "article_url": article_url,
            })

    return articles


# --------------------------------------------------
# 6. VALIDATE ARTICLE URLS
# --------------------------------------------------

def is_valid_article_url(url):
    """Keep article links from Punjabi Tribune only."""

    parsed = urlparse(url)

    return (
        parsed.netloc.endswith("punjabitribuneonline.com")
        and parsed.path.startswith("/news/")
    )


# --------------------------------------------------
# 7. SCRAPE ALL TEN PAGES
# --------------------------------------------------

def scrape_agriculture():

    all_articles = []

    for page_number in range(1, TOTAL_PAGES + 1):

        html, page_url = fetch_page(page_number)

        if not html:
            logging.warning(
                "Skipping page %s because it could not be fetched.",
                page_number
            )
            time.sleep(REQUEST_DELAY)
            continue

        soup = BeautifulSoup(html, "lxml")

        # First choice: structured JSON-LD.
        articles = extract_from_json_ld(soup)

        # Fallback: visible article cards.
        if not articles:
            logging.warning(
                "No JSON-LD articles on page %s. Trying HTML selectors.",
                page_number
            )
            articles = extract_from_html(soup)

        valid_count = 0

        for article in articles:

            headline = article["headline"].strip()
            article_url = article["article_url"].strip()

            if not headline or not is_valid_article_url(article_url):
                continue

            all_articles.append({
                "headline": headline,
                "article_url": article_url,
                "source_website": "Punjabi Tribune",
                "source_category": "Agriculture",
                "target_label": LABEL,
                "language_format": "Gurmukhi",
                "page_number": page_number,
                "category_page_url": page_url,
                "scraped_at": datetime.now(
                    timezone.utc
                ).isoformat(),
            })

            valid_count += 1

        logging.info(
            "Page %s: extracted %s valid headlines.",
            page_number,
            valid_count
        )

        time.sleep(REQUEST_DELAY)

    return all_articles


# --------------------------------------------------
# 8. REMOVE DUPLICATES AND SAVE CSV
# --------------------------------------------------

def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    articles = scrape_agriculture()

    if not articles:
        logging.error("No headlines were collected.")
        return

    df = pd.DataFrame(articles)

    # Remove duplicate article URLs.
    df = df.drop_duplicates(
        subset=["article_url"],
        keep="first"
    )

    # Remove duplicate headlines as an additional safeguard.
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
    print("PUNJABI TRIBUNE AGRICULTURE SCRAPING COMPLETED")
    print("=" * 55)

    print(f"Pages attempted: {TOTAL_PAGES}")
    print(f"Unique headlines collected: {len(df)}")
    print(f"Assigned label: {LABEL}")
    print(f"Output file: {OUTPUT_FILE}")

    print("\nHeadlines collected by page:")
    print(df.groupby("page_number").size())

    print("\nLabel distribution:")
    print(df["target_label"].value_counts())

    print("\nFirst five headlines:")
    print(df[["headline", "target_label"]].head().to_string(index=False))


if __name__ == "__main__":
    main()
