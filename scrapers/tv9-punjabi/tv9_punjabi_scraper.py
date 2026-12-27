"""
TV9 Punjabi (tv9punjabi.com) scraper.

All categories:   python scrapers/tv9-punjabi/tv9_punjabi_scraper.py
Some categories:  python scrapers/tv9-punjabi/tv9_punjabi_scraper.py politics

There is no politics section, so politics comes from the elections section
and the site's political topic pages.
"""

import re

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

BASE_URL = "https://tv9punjabi.com"
# The elections page loads older stories through this address.
ELECTIONS = (
    BASE_URL + "/pagecategory/taxonomies-loadmore"
    "?pageNumber={page}&ppp=24&intTermId=25375&strCatDisplay=1"
)
TOPICS = [
    "punjab-vidhansabha-election", "punjab-government", "aam-aadmi-party",
    "shiromani-akali-dal", "narendra-modi", "chandigarh-nagar-nigam",
    "punjab-congress", "punjab-bjp", "rahul-gandhi", "arvind-kejriwal",
]


def keep(headline, url, label):
    return label != "Politics" or bool(POLITICS.search(headline))


SITE = {
    "name": "TV9 Punjabi",
    "slug": "tv9_punjabi",
    "base_url": BASE_URL,
    "categories": {
        "Politics": [ELECTIONS]
        + [f"{BASE_URL}/topic/{topic}?page={{page}}" for topic in TOPICS],
        "Agriculture": BASE_URL + "/agriculture/page/{page}",
        "Business": BASE_URL + "/business/page/{page}",
        "Entertainment": BASE_URL + "/entertainment/page/{page}",
        "Sports": BASE_URL + "/sports/page/{page}",
    },
    # Article URLs end in a numeric id. Galleries and videos are skipped.
    "article_pattern": (
        r"^https://tv9punjabi\.com/(?!photo-gallery/|videos/|web-stories/|topic/)"
        r".+-\d{6,}/?$"
    ),
    # Main listing only, so the sidebar's latest stories are left out.
    "selector": (
        ".tv9_landingWidget a[href], .tv9_listingWidget h3 a[href], "
        "figure:not(.smallstory) a[href]"
    ),
    "keep": keep,
}

if __name__ == "__main__":
    # 15 stories a page. Agriculture ends at about page 11.
    run_site(SITE, total_pages=30)
