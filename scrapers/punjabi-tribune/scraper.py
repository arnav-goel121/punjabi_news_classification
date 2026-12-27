
"""
Punjabi Tribune News Scraper
----------------------------
Collects publicly accessible news article metadata and text.

Source: https://www.punjabitribuneonline.com/

Output:
    data/raw/punjabi_tribune_raw.csv

Important:
    - Starts with category pages.
    - Extracts article cards using selectors identified
      in the supplied homepage HTML.
    - Visits article pages for full text.
    - Supports pagination links discovered in HTML.
    - Removes duplicate article URLs.
    - Uses polite request delays.
    - Does not generate artificial language variants.
"""

import re
import time
import logging
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
import pandas as pd

from bs4 import BeautifulSoup
from tqdm import tqdm


# =========================================================
# 1. CONFIGURATION
# =========================================================

BASE_URL = "https://www.punjabitribuneonline.com"

PROJECT_ROOT = Path(__file__).resolve().parents[2]

OUTPUT_DIR = PROJECT_ROOT / "data" / "raw"

OUTPUT_FILE = OUTPUT_DIR / "punjabi_tribune_raw.csv"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Number of category pages to visit at most.
MAX_PAGES_PER_CATEGORY = 20

# Maximum number of unique article URLs to collect.
MAX_ARTICLES = 5000

# Delay between requests, in seconds.
REQUEST_DELAY = 2.0

# Set to False if you only want headlines and summaries.
FETCH_ARTICLE_TEXT = True


# =========================================================
# 2. CATEGORY CONFIGURATION
# =========================================================

# These are actual section paths found in the supplied HTML.
# The target_label is a proposed project classification.
# It must be checked against the article's actual content.

CATEGORIES = {

    "agriculture": {
        "url": "/news/agriculture/",
        "target_label": "Agriculture"
    },

    "sports": {
        "url": "/news/sports/",
        "target_label": "Sports"
    },

    "business": {
        "url": "/news/business/",
        "target_label": "Business"
    },

    "punjab": {
        "url": "/news/punjab/",
        "target_label": "REVIEW_REQUIRED"
    },

    "nation": {
        "url": "/news/nation/",
        "target_label": "REVIEW_REQUIRED"
    },

    "entertainment": {
        "url": "/news/satrang/",
        "target_label": "REVIEW_REQUIRED"
    }

}


# =========================================================
# 3. LOGGING
# =========================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


# =========================================================
# 4. HTTP SESSION
# =========================================================

session = requests.Session()

session.headers.update({

    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),

    "Accept-Language": "pa-IN,pa;q=0.9,en;q=0.8"

})


def fetch_page(url):
    """
    Downloads a webpage and returns its HTML.

    Handles connection errors and HTTP errors.
    """

    try:

        response = session.get(
            url,
            timeout=25
        )

        response.raise_for_status()

        # Respect the server with a delay after requests.
        time.sleep(REQUEST_DELAY)

        return response.text

    except requests.RequestException as error:

        logger.warning(
            "Could not fetch %s: %s",
            url,
            error
        )

        return None


# =========================================================
# 5. TEXT CLEANING
# =========================================================

def clean_text(text):
    """
    Removes unnecessary whitespace and HTML entities.
    Preserves Punjabi Unicode characters.
    """

    if not text:
        return ""

    text = text.replace("\xa0", " ")

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


# =========================================================
# 6. URL VALIDATION
# =========================================================

def is_valid_article_url(url):
    """
    Accepts URLs belonging to Punjabi Tribune news pages.
    Avoids category and external links.
    """

    if not url:
        return False

    parsed = urlparse(url)

    if parsed.netloc.lower() not in {
        "www.punjabitribuneonline.com",
        "punjabitribuneonline.com"
    }:
        return False

    path = parsed.path.rstrip("/")

    if not path.startswith("/news/"):
        return False

    # Article URLs normally have at least:
    # /news/category/article-slug/
    parts = path.strip("/").split("/")

    return len(parts) >= 3


# =========================================================
# 7. ARTICLE CARD EXTRACTION
# =========================================================

def extract_article_cards(html, category_name):
    """
    Extracts article information from category/homepage HTML.

    Selectors are based on the supplied HTML.
    """

    soup = BeautifulSoup(
        html,
        "lxml"
    )

    articles = []

    # Main article card selector identified in HTML.
    cards = soup.select("article.card-df")

    for card in cards:

        # Headline and article URL.
        headline_element = card.select_one(
            ".h2-title h2 a"
        )

        if not headline_element:
            continue

        headline = clean_text(
            headline_element.get_text(" ", strip=True)
        )

        article_url = urljoin(
            BASE_URL,
            headline_element.get("href", "")
        )

        if not headline or not is_valid_article_url(article_url):
            continue

        # Section/category.
        category_element = card.select_one(
            ".catg h3 a"
        )

        source_category = ""

        if category_element:

            source_category = clean_text(
                category_element.get_text(" ", strip=True)
            )

        # Article summary.
        summary_element = card.select_one(
            ".excerpt p"
        )

        summary = ""

        if summary_element:

            summary = clean_text(
                summary_element.get_text(" ", strip=True)
            )

        # Author.
        author_element = card.select_one(
            ".authr h5 a"
        )

        author = ""

        if author_element:

            author = clean_text(
                author_element.get_text(" ", strip=True)
            )

            author = re.sub(
                r"^BY\s*",
                "",
                author,
                flags=re.IGNORECASE
            )

        # Publication timestamp.
        time_element = card.select_one(
            ".p-time"
        )

        published_at = ""

        if time_element:

            published_at = (
                time_element.get("timestamp")
                or clean_text(time_element.get_text(" ", strip=True))
            )

        articles.append({

            "headline": headline,

            "article_url": article_url,

            "source_website": "Punjabi Tribune",

            "source_category": source_category,

            "scraped_category": category_name,

            "summary": summary,

            "author": author,

            "published_at": published_at

        })

    return articles


# =========================================================
# 8. PAGINATION DISCOVERY
# =========================================================

def discover_next_page(soup, current_url, visited_pages):
    """
    Looks for a real next-page link in the HTML.

    Does not assume that a particular pagination URL
    pattern exists.
    """

    candidates = []

    # Common rel=next links.
    candidates.extend(
        soup.select('a[rel="next"]')
    )

    # Common pagination containers.
    candidates.extend(
        soup.select(
            ".pagination a, "
            ".page-numbers a, "
            ".nav-links a"
        )
    )

    for link in candidates:

        href = link.get("href")

        if not href:
            continue

        next_url = urljoin(
            current_url,
            href
        )

        if next_url in visited_pages:
            continue

        if urlparse(next_url).netloc != urlparse(BASE_URL).netloc:
            continue

        text = clean_text(
            link.get_text(" ", strip=True)
        ).lower()

        rel = link.get("rel", [])

        if (
            "next" in rel
            or text in {"next", "»", "›", "ਅੱਗੇ"}
            or "next" in (link.get("aria-label", "").lower())
        ):

            return next_url

    return None


# =========================================================
# 9. CATEGORY SCRAPING
# =========================================================

def scrape_category(category_name, category_config):
    """
    Scrapes article cards from one category.

    Follows next-page links where available.
    """

    logger.info(
        "Starting category: %s",
        category_name
    )

    current_url = urljoin(
        BASE_URL,
        category_config["url"]
    )

    visited_pages = set()

    collected_articles = []

    for page_number in range(
        1,
        MAX_PAGES_PER_CATEGORY + 1
    ):

        if current_url in visited_pages:
            break

        visited_pages.add(current_url)

        logger.info(
            "%s | Page %s | %s",
            category_name,
            page_number,
            current_url
        )

        html = fetch_page(current_url)

        if not html:
            break

        soup = BeautifulSoup(
            html,
            "lxml"
        )

        page_articles = extract_article_cards(
            html,
            category_name
        )

        if not page_articles:
            logger.warning(
                "No article cards found on %s",
                current_url
            )

        collected_articles.extend(
            page_articles
        )

        next_url = discover_next_page(
            soup,
            current_url,
            visited_pages
        )

        if not next_url:
            logger.info(
                "No discoverable next-page link for %s",
                category_name
            )
            break

        current_url = next_url

    return collected_articles


# =========================================================
# 10. FULL ARTICLE TEXT EXTRACTION
# =========================================================

def extract_article_text(html):
    """
    Extracts article text from an individual article page.

    Uses several possible content selectors because
    article layouts may differ.
    """

    soup = BeautifulSoup(
        html,
        "lxml"
    )

    # First try structured article markup.
    article = soup.select_one(
        "article"
    )

    if article:

        # Try common article content containers.
        selectors = [

            ".article-content",

            ".entry-content",

            ".story-content",

            ".post-content",

            ".article-body",

            ".story-description"

        ]

        for selector in selectors:

            content = article.select_one(
                selector
            )

            if content:

                # Remove unwanted elements.
                for unwanted in content.select(
                    "script, style, nav, "
                    ".social-share, .advertisement, "
                    ".related-articles"
                ):

                    unwanted.decompose()

                paragraphs = content.select("p")

                text = " ".join(
                    clean_text(p.get_text(" ", strip=True))
                    for p in paragraphs
                )

                if text:
                    return text

        # Fallback: collect paragraphs from article.
        paragraphs = article.select("p")

        if paragraphs:

            return " ".join(
                clean_text(p.get_text(" ", strip=True))
                for p in paragraphs
            )

    # Final fallback: structured metadata.
    description = soup.select_one(
        'meta[property="og:description"]'
    )

    if description:

        return clean_text(
            description.get("content", "")
        )

    return ""


# =========================================================
# 11. ARTICLE DETAIL SCRAPING
# =========================================================

def enrich_article(article):
    """
    Visits an article URL and extracts full article text.
    """

    if not FETCH_ARTICLE_TEXT:

        article["article_text"] = ""

        return article

    html = fetch_page(
        article["article_url"]
    )

    if not html:

        article["article_text"] = ""

        return article

    article["article_text"] = extract_article_text(
        html
    )

    return article


# =========================================================
# 12. MAIN SCRAPER
# =========================================================

def main():

    all_articles = []

    logger.info(
        "Starting Punjabi Tribune scraper"
    )

    # Scrape each configured section.
    for category_name, config in CATEGORIES.items():

        category_articles = scrape_category(
            category_name,
            config
        )

        all_articles.extend(
            category_articles
        )

        logger.info(
            "%s articles discovered: %s",
            category_name,
            len(category_articles)
        )

    if not all_articles:

        logger.error(
            "No articles collected. "
            "Check website accessibility and HTML selectors."
        )

        return

    # Remove duplicate article URLs.
    df = pd.DataFrame(
        all_articles
    )

    df = df.drop_duplicates(
        subset=["article_url"]
    )

    # Limit collection size.
    df = df.head(
        MAX_ARTICLES
    ).copy()

    # Keep the original scraped category separately.
    label_mapping = {
        name: config["target_label"]
        for name, config in CATEGORIES.items()
    }

    df["target_label"] = df[
        "scraped_category"
    ].map(label_mapping).fillna("REVIEW_REQUIRED")

    # Add language fields for our future multilingual dataset.
    df["language_format"] = "Gurmukhi"

    df["romanized_headline"] = ""

    df["code_mixed_headline"] = ""

    # Fetch full article content.
    if FETCH_ARTICLE_TEXT:

        logger.info(
            "Fetching individual article pages..."
        )

        enriched_articles = []

        for article in tqdm(
            df.to_dict("records"),
            desc="Article details"
        ):

            enriched_articles.append(
                enrich_article(article)
            )

        df = pd.DataFrame(
            enriched_articles
        )

    # Remove empty headlines.
    df["headline"] = df["headline"].astype(str).str.strip()

    df = df[
        df["headline"] != ""
    ]

    # Save CSV.
    df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    # Final statistics.
    print("\n" + "=" * 55)

    print("PUNJABI TRIBUNE SCRAPING COMPLETED")

    print("=" * 55)

    print(
        "Total unique articles:",
        len(df)
    )

    print(
        "\nArticles by scraped category:"
    )

    print(
        df["scraped_category"].value_counts()
    )

    print(
        "\nTarget label status:"
    )

    print(
        df["target_label"].value_counts()
    )

    print(
        "\nArticle text successfully collected:",
        (df["article_text"].str.len() > 0).sum()
    )

    print(
        "\nCSV saved at:",
        OUTPUT_FILE
    )

    print("=" * 55)


# =========================================================
# 13. ENTRY POINT
# =========================================================

if __name__ == "__main__":

    main()
