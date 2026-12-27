"""
Punjabi Jagran (www.punjabijagran.com) scraper.

All categories:   python scrapers/punjabi-jagran/punjabi_jagran_scraper.py
Some categories:  python scrapers/punjabi-jagran/punjabi_jagran_scraper.py politics

The site's robots.txt does not allow its paginated pages. Each address below
is therefore read once, and many topic pages of about 20 stories are used
instead of going back through older pages.
"""

import re
from urllib.parse import urlparse

from site_scraper import run_site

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

AGRICULTURE = re.compile(
    "ਕਿਸਾਨ|ਖੇਤ|ਫ਼ਸਲ|ਫਸਲ|ਝੋਨ|ਕਣਕ|ਪਰਾਲੀ|ਮੰਡੀ|ਐੱਮਐੱਸਪੀ|ਐਮਐਸਪੀ|ਗੰਨ|ਕਪਾਹ|ਨਰਮਾ|"
    "ਆਲੂ|ਸਬਜ਼ੀ|ਬਾਗ਼ਬਾਨੀ|ਬਾਗਬਾਨੀ|ਡੇਅਰੀ|ਪਸ਼ੂ|ਮੱਝ|ਗਾਵਾਂ|ਖਾਦ|ਯੂਰੀਆ|ਬੀਜ|ਟਰੈਕਟਰ|ਸਿੰਚਾਈ|"
    "ਬਾਸਮਤੀ|ਮੱਕੀ|ਸਰ੍ਹੋਂ|ਪੀਏਯੂ|ਕਾਸ਼ਤ|"
    r"\b(?:MSP|PAU|Kisan|Farmer|Farmers|Farming|Crop)\b"
)

BASE_URL = "https://www.punjabijagran.com"

POLITICS_TOPICS = [
    "punjab-politics", "punjab-election", "congress", "bjp", "aap",
    "akali-dal", "bhagwant-mann", "rahul-gandhi", "narendra-modi",
    "amit-shah", "lok-sabha", "rajya-sabha", "parliament",
    "parliament-winter-session", "arvind-kejriwal", "sukhbir-badal",
    "mamata-banerjee", "mallikarjun-kharge", "akhilesh-yadav",
    "yogi-adityanath", "election-commission", "supreme-court",
    "vidhan-sabha", "cabinet", "governor", "nda", "india-alliance",
    "priyanka-gandhi", "sonia-gandhi", "raja-warring", "partap-bajwa",
    "charanjit-channi", "bikram-majithia", "sunil-jakhar", "ravneet-bittu",
    "harpal-cheema", "punjab-congress", "punjab-bjp", "delhi-politics",
    "haryana-politics", "bihar-politics", "up-politics", "uttar-pradesh",
    "west-bengal", "nitin-nabin", "bsp", "mp", "mla", "municipal-elections",
    "panchayat-elections", "delimitation", "amritpal-singh",
]
AGRICULTURE_TOPICS = [
    "farmers", "kisan", "agriculture", "farming", "paddy", "wheat",
    "stubble-burning", "parali", "msp", "farmers-protest", "kisan-andolan",
    "pm-kisan", "pau", "sugarcane", "cotton", "potato", "fertilizer",
    "urea", "dairy", "mandi", "crop", "basmati", "horticulture",
    "vegetables", "tractor", "kisan-morcha",
]


def pages(topics):
    return [f"{BASE_URL}/topics/{topic}" for topic in topics]


def keep(headline, url, label):
    section = urlparse(url).path.split("/")[1]
    if label == "Politics":
        return (section in {"punjab", "national", "elections"}
                and bool(POLITICS.search(headline)))
    if label == "Agriculture":
        return section == "agriculture" or (
            section in {"punjab", "national", "business"}
            and bool(AGRICULTURE.search(headline)))
    # General section pages can list stories from elsewhere on the site.
    return section in {"business", "markets", "sports", "cricket",
                       "entertainment"}


SITE = {
    "name": "Punjabi Jagran",
    "slug": "punjabi_jagran",
    "base_url": BASE_URL,
    "categories": {
        "Politics": pages(POLITICS_TOPICS),
        "Agriculture": [BASE_URL + "/agriculture-news-punjabi.html"]
        + pages(AGRICULTURE_TOPICS),
        "Business": [BASE_URL + "/business-news-punjabi.html"],
        "Entertainment": [
            BASE_URL + "/entertainment-news-punjabi.html",
            BASE_URL + "/entertainment/pollywood-news-punjabi.html",
            BASE_URL + "/entertainment/bollywood-news-punjabi.html",
        ],
        "Sports": [
            BASE_URL + "/sports-news-punjabi.html",
            BASE_URL + "/cricket-news-punjabi.html",
        ],
    },
    # Article URLs end in a numeric id.
    "article_pattern": r"^https://www\.punjabijagran\.com/.+-\d{6,}\.html$",
    "selector": ".listingSide a[href]",
    "title_selector": "h2, h3, .h3",
    "keep": keep,
}

if __name__ == "__main__":
    run_site(SITE, total_pages=1)
