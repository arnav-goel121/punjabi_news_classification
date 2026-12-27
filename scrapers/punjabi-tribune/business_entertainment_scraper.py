
import json
import time
import logging
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import requests
import pandas as pd
from bs4 import BeautifulSoup


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_URL = "https://www.punjabitribuneonline.com"

TOTAL_PAGES = 10
REQUEST_DELAY = 2

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_ROOT / "data" / "raw"

# Candidate category paths and their project labels.
CATEGORIES = {
    "business": {
        "path": "/news/business",
        "label": "Business"
    },
    "entertainment": {
        "path": "/news/satrang",
        "label": "Entertainment"
    }
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "pa-IN,pa;q=0.9,en;q=0.8"
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

session = requests.Session()
session.headers.update(HEADERS)


# --------------------------------------------------
# FETCH PAGE
# --------------------------------------------------

def fetch_page(category_path, page_number):

    url = f"{BASE_URL}{category_path}/page/{page_number}"

    logging.info("Fetching: %s", url)

    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()

        if "text/html" not in response.headers.get(
            "Content-Type", ""
        ):
            return None, url

        return response.text, url

    except requests.RequestException as error:
        logging.error("Request failed: %s", error)
        return None, url


# --------------------------------------------------
# FIND JSON-LD ITEMLIST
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
# EXTRACT JSON-LD ARTICLES
# --------------------------------------------------

def extract_json_ld(soup):

    articles = []

    for script in soup.find_all(
        "script",
        type="application/ld+json"
    ):

        raw = script.string or script.get_text(strip=True)

        if not raw:
            continue

        try:
            data = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            continue

        for item_list in find_item_lists(data):

            for element in item_list.get(
                "itemListElement", []
            ):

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
                            BASE_URL, article_url
                        )
                    })

    return articles


# --------------------------------------------------
# HTML FALLBACK
# --------------------------------------------------

def extract_html(soup):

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
# URL VALIDATION
# --------------------------------------------------

def valid_url(url):

    parsed = urlparse(url)

    return (
        parsed.scheme in ("http", "https")
        and parsed.netloc.endswith(
            "punjabitribuneonline.com"
        )
        and parsed.path.startswith("/news/")
    )


def get_url_section(url):

    parts = [
        part for part in urlparse(url).path.split("/")
        if part
    ]

    if len(parts) >= 2 and parts[0] == "news":
        return parts[1]

    return "unknown"


# --------------------------------------------------
# SCRAPE ONE CATEGORY
# --------------------------------------------------

def scrape_category(category_name, config):

    category_path = config["path"]
    label = config["label"]

    all_articles = []

    logging.info("=" * 55)
    logging.info("STARTING CATEGORY: %s", label)
    logging.info("=" * 55)

    for page_number in range(1, TOTAL_PAGES + 1):

        html, page_url = fetch_page(
            category_path,
            page_number
        )

        if not html:
            logging.warning(
                "Page %s unavailable for %s",
                page_number,
                label
            )
            time.sleep(REQUEST_DELAY)
            continue

        soup = BeautifulSoup(html, "lxml")

        articles = extract_json_ld(soup)

        if not articles:
            logging.warning(
                "JSON-LD unavailable. Trying HTML fallback."
            )
            articles = extract_html(soup)

        count = 0

        for article in articles:

            headline = article["headline"].strip()
            article_url = article["article_url"].strip()

            if not headline or not valid_url(article_url):
                continue

            all_articles.append({

                "headline": headline,

                "article_url": article_url,

                "source_website": "Punjabi Tribune",

                "source_category": label,

                "article_url_section": get_url_section(
                    article_url
                ),

                "target_label": label,

                "language_format": "Gurmukhi",

                "page_number": page_number,

                "category_page_url": page_url,

                "scraped_at": datetime.now(
                    timezone.utc
                ).isoformat()

            })

            count += 1

        logging.info(
            "%s | Page %s | Headlines: %s",
            label,
            page_number,
            count
        )

        time.sleep(REQUEST_DELAY)

    return all_articles


# --------------------------------------------------
# SAVE CATEGORY CSV
# --------------------------------------------------

def save_category(category_name, articles):

    if not articles:
        logging.warning(
            "No articles collected for %s",
            category_name
        )
        return

    df = pd.DataFrame(articles)

    df = df.drop_duplicates(
        subset=["article_url"],
        keep="first"
    )

    df = df.drop_duplicates(
        subset=["headline"],
        keep="first"
    )

    df = df.reset_index(drop=True)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output_file = (
        OUTPUT_DIR /
        f"punjabi_tribune_{category_name}.csv"
    )

    df.to_csv(
        output_file,
        index=False,
        encoding="utf-8-sig"
    )

    print("\n" + "=" * 50)
    print(f"{category_name.upper()} COMPLETED")
    print("=" * 50)

    print("Unique headlines:", len(df))
    print("Output:", output_file)

    print("\nArticles per page:")
    print(df.groupby("page_number").size())

    print("\nArticle URL sections:")
    print(df["article_url_section"].value_counts())

    print("\nLabel distribution:")
    print(df["target_label"].value_counts())


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    for category_name, config in CATEGORIES.items():

        articles = scrape_category(
            category_name,
            config
        )

        save_category(
            category_name,
            articles
        )


if __name__ == "__main__":
    main()
