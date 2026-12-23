"""Download full articles with their publish time into data/articles/YYYY-MM-DD.jsonl.

Usage: python fetch_articles.py 2026-10-29 2026-12-22

Only sites whose public WordPress API answers by date are listed.
Publish times are the site's local (Cairo) time. Existing days are skipped.
"""
import datetime as dt
import html
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "articles"
SITES = ["alborsaanews.com", "dailynewsegypt.com"]
URL = ("https://www.{}/wp-json/wp/v2/posts?after={}T00:00:00&before={}T23:59:59"
       "&per_page=100&page={}&_fields=date,title,content")


def plain(markup):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def fetch_day(site, day):
    rows, page, pages = [], 1, 1
    while page <= pages:
        request = urllib.request.Request(URL.format(site, day, day, page),
                                         headers={"User-Agent": "Mozilla/5.0"})
        for attempt in range(6):
            try:
                with urllib.request.urlopen(request, timeout=60) as response:
                    pages = int(response.headers.get("X-WP-TotalPages", 1))
                    posts = json.load(response)
                break
            except urllib.error.HTTPError as error:
                if error.code != 429 or attempt == 5:
                    raise
                print(f"{site} asked to slow down, waiting {attempt + 1} min", flush=True)
                time.sleep(60 * (attempt + 1))
        rows += [{"site": site, "time": post["date"], "title": plain(post["title"]["rendered"]),
                  "text": plain(post["content"]["rendered"])} for post in posts]
        page += 1
        time.sleep(4)
    return rows


if __name__ == "__main__":
    day, end = (dt.date.fromisoformat(a) for a in sys.argv[1:3])
    OUT.mkdir(parents=True, exist_ok=True)
    while day <= end:
        path = OUT / f"{day}.jsonl"
        if not path.exists():
            rows = [row for site in SITES for row in fetch_day(site, day)]
            path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                            encoding="utf-8")
            print(day, len(rows), flush=True)
        day += dt.timedelta(days=1)
