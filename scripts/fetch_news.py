"""Collect dated headlines from Google News RSS into data/news/YYYY-MM-DD.jsonl.

Usage: python fetch_news.py 2026-11-01 2026-12-22 [local]

"local" searches the chosen Egyptian outlets and writes to data/news_local.

Item times in the feed are often date-only, so a prediction for session D
must use files dated D-1 and earlier, never D itself.
"""
import datetime as dt
import json
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "news"

QUERIES = [
    ("ar", "البورصة المصرية"),
    ("ar", "الاقتصاد المصري"),
    ("ar", "البنك المركزي المصري الفائدة الدولار"),
    ("en", "Federal Reserve interest rates markets"),
    ("en", "oil prices OR war OR sanctions Middle East economy"),
]
LOCAL_QUERIES = [
    ("ar", "البورصة (site:mubasher.info OR site:alborsaanews.com OR site:hapijournal.com OR site:almalnews.com)"),
    ("en", "Egypt economy OR stocks (site:english.ahram.org.eg OR site:dailynewsegypt.com OR site:arabfinance.com)"),
]
LOCALES = {"ar": "hl=ar&gl=EG&ceid=EG:ar", "en": "hl=en-US&gl=US&ceid=US:en"}


def fetch(lang, query, day):
    q = f"{query} after:{day} before:{day + dt.timedelta(days=1)}"
    url = f"https://news.google.com/rss/search?q={urllib.parse.quote(q)}&{LOCALES[lang]}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as res:
        root = ET.fromstring(res.read())
    for item in root.iter("item"):
        published = parsedate_to_datetime(item.findtext("pubDate"))
        if published.date() == day:  # drop anything outside the asked day
            yield {
                "published": published.isoformat(),
                "title": item.findtext("title"),
                "source": item.findtext("source"),
                "query": query,
            }


def main(start, end, queries=QUERIES, out=OUT):
    out.mkdir(parents=True, exist_ok=True)
    day = start
    while day <= end:
        path = out / f"{day}.jsonl"
        if not path.exists():
            seen, rows, failed = set(), [], False
            for lang, query in queries:
                try:
                    for row in fetch(lang, query, day):
                        if row["title"] not in seen:
                            seen.add(row["title"])
                            rows.append(row)
                except Exception as error:
                    print(day, query.encode("ascii", "replace"), error, flush=True)
                    if getattr(error, "code", None) == 429:
                        sys.exit("rate limited: stop and rerun later")
                    failed = True
                time.sleep(15)
            if failed:  # leave no file, so a rerun retries this day
                print(day, "skipped", flush=True)
            else:
                path.write_text(
                    "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                    encoding="utf-8",
                )
                print(day, len(rows), flush=True)
        day += dt.timedelta(days=1)


if __name__ == "__main__":
    extra = (LOCAL_QUERIES, OUT.parent / "news_local") if "local" in sys.argv[3:] else ()
    main(dt.date.fromisoformat(sys.argv[1]), dt.date.fromisoformat(sys.argv[2]), *extra)
