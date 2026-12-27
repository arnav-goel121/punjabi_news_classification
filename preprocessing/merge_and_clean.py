"""
Merge every CSV in data/raw into one clean, balanced dataset.

Run from anywhere:  python preprocessing/merge_and_clean.py
Needs:              pandas, numpy, scikit-learn

Reads   data/raw/*.csv                      (never changed)
        preprocessing/reviewed_labels.csv   (labels corrected by reading)
Writes  data/processed/clean_dataset.csv    every usable headline
        data/processed/balanced_dataset.csv same number per category
        data/processed/removed_rows.csv     each dropped row, with the reason
        data/processed/relabelled_rows.csv  each row moved to another category
"""

import re
import unicodedata
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
REVIEWED = Path(__file__).with_name("reviewed_labels.csv")

COLUMNS = [
    "headline", "article_url", "source_website", "source_category",
    "article_url_section", "target_label", "language_format",
    "page_number", "category_page_url", "scraped_at",
]
# Punjabi Tribune's "Satrang" pages mix essays, stories and poems with film
# news, so their Entertainment label is not reliable.
EXCLUDED_FILES = {"punjabi_tribune_entertainment.csv"}
NEAR_DUPLICATE = 0.75
# Below the smallest category, so no website has to supply too much of one.
BALANCED_SIZE = 1500
SEED = 42

QUOTES = str.maketrans({
    "‘": "'", "’": "'", "`": "'", "“": '"', "”": '"', "–": "-", "—": "-",
    "\u00a0": " ", "\u200b": None, "\u200c": None, "\u200d": None,
    "\ufeff": None,
})
# Section tags and site names give the category or website away.
TAG = re.compile(
    r"^(?:(?:punjab|farming|farmers?|agriculture|sports?|cricket/sports|sad|"
    r"big|good|tech|business|entertainment|breaking|latest)\s*(?:news)\s*"
    r"(?:-\s*agriculture)?|video|big breaking|explainer)\s*[:|]\s*",
    re.IGNORECASE,
)
SITE_NAME = re.compile(r"\s*\|?\s*\babp\s+san\w*\s*\|?\s*$", re.IGNORECASE)


def clean_headline(text):
    text = unicodedata.normalize("NFC", str(text)).translate(QUOTES)
    text = SITE_NAME.sub("", TAG.sub("", text.strip()))
    return re.sub(r"\s+", " ", text).strip(" |")


def match_key(text):
    """Letters, vowel signs and digits only, for finding repeats."""
    kept = "".join(
        c if unicodedata.category(c)[0] in "LMN" else " " for c in text.lower()
    )
    return " ".join(kept.split())


def url_section(url):
    parts = [p for p in urlparse(url).path.split("/") if p and p != "news"]
    return parts[0] if len(parts) > 1 else "unknown"


def load_raw():
    frames = []
    for path in sorted(RAW.glob("*.csv")):
        frame = pd.read_csv(path, dtype=str, encoding="utf-8-sig")
        frame = frame.reindex(columns=COLUMNS)
        frame["file"] = path.name
        frames.append(frame)
    df = pd.concat(frames, ignore_index=True)
    missing = df["article_url_section"].isna()
    df.loc[missing, "article_url_section"] = (
        df.loc[missing, "article_url"].map(url_section)
    )
    df["headline_original"] = df["headline"]
    df["headline"] = df["headline"].map(clean_headline)
    df["key"] = df["headline"].map(match_key)
    return df


def near_duplicates(df):
    """Rows that nearly repeat an earlier headline with the same label."""
    text = df["key"].str.replace(r"\d+", "0", regex=True)
    matrix = TfidfVectorizer(
        analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True
    ).fit_transform(text)
    labels, dropped = df["target_label"].to_numpy(), set()
    for start in range(0, len(df), 1000):
        block = (matrix[start:start + 1000] @ matrix.T).tocoo()
        close = block.data > NEAR_DUPLICATE
        for i, j in sorted(zip(block.row[close] + start, block.col[close])):
            if i < j and i not in dropped and labels[i] == labels[j]:
                dropped.add(j)
    return df.index[sorted(dropped)]


def take_evenly(group, size):
    """Take `size` rows, as evenly as possible across websites."""
    left, chosen = size, []
    parts = sorted(
        (part for _, part in group.groupby("source_website")), key=len
    )
    for n, part in enumerate(parts):
        take = min(len(part), -(-left // (len(parts) - n)))
        chosen.append(part.sample(take, random_state=SEED))
        left -= take
    return pd.concat(chosen)


def main():
    df, removed = load_raw(), []
    print(f"Raw rows: {len(df)}")

    def drop(rows, reason):
        nonlocal df
        removed.append(df.loc[rows].assign(reason=reason))
        df = df.drop(index=rows)
        print(f"  removed {len(rows):4}  {reason}")

    drop(df.index[df["file"].isin(EXCLUDED_FILES)],
         "Unreliable section (Punjabi Tribune Satrang)")

    reviewed = pd.read_csv(REVIEWED, dtype=str, encoding="utf-8-sig")
    reviewed = reviewed.set_index("article_url")
    action = df["article_url"].map(reviewed["action"])
    drop(df.index[action == "remove"], "Off-topic, checked by reading")
    new_label = df["article_url"].map(reviewed["new_label"])
    moved = df.index[new_label.notna() & (new_label != df["target_label"])]
    df.loc[moved, "target_label"] = new_label[moved]
    print(f"  moved   {len(moved):4}  to the correct category")

    conflict = (
        (df.groupby("key")["target_label"].transform("nunique") > 1)
        | (df.groupby("article_url")["target_label"].transform("nunique") > 1)
    )
    drop(df.index[conflict], "Same story under two categories")
    drop(df.index[df.duplicated("key") | df.duplicated("article_url")],
         "Exact repeat")
    drop(near_duplicates(df), "Near repeat of another headline")

    size = min(BALANCED_SIZE, df["target_label"].value_counts().min())
    balanced = pd.concat(
        take_evenly(group, size) for _, group in df.groupby("target_label")
    )

    OUT.mkdir(parents=True, exist_ok=True)
    keep = COLUMNS + ["headline_original"]
    outputs = {
        "clean_dataset": df[keep],
        "balanced_dataset": balanced[keep].sample(frac=1, random_state=SEED),
        "removed_rows": pd.concat(removed)[keep + ["file", "reason"]],
        "relabelled_rows": df.loc[df.index.intersection(moved), keep],
    }
    for name, frame in outputs.items():
        frame.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8-sig")
        print(f"{name}.csv: {len(frame)} rows")
    for name in ("clean_dataset", "balanced_dataset"):
        print(f"\n{name}")
        print(pd.crosstab(outputs[name]["target_label"],
                          outputs[name]["source_website"], margins=True)
              .to_string())


if __name__ == "__main__":
    main()
