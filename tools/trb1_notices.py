"""Strict Headway company index and linked article evidence. Never infers a session."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from hashlib import sha256
from urllib.request import build_opener, HTTPRedirectHandler, Request
import json
import re

from bs4 import BeautifulSoup

INDEX = "https://hw.online/company-news/company/"
VERSION = "headway-company-content-v1"
ARTICLE = re.compile(r"/company-news/[a-z0-9-]+/")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Unexpected Headway redirect")


def fetch(url):
    request = Request(url, headers={"User-Agent": "TRB1-calendar-monitor/1.0",
                                    "Cache-Control": "no-cache"})
    with build_opener(NoRedirect).open(request, timeout=8) as response:
        if (response.status != 200 or response.geturl() != url or
                response.headers.get_content_type() != "text/html"):
            raise ValueError("Unverified Headway source")
        age = (datetime.now(timezone.utc) - parsedate_to_datetime(response.headers["Date"])).total_seconds()
        raw = response.read(2_000_001)
        if (not -10 <= age <= 300 or int(response.headers.get("Age", 0)) > 300 or
                len(raw) > 2_000_000 or int(response.headers.get("Content-Length", len(raw))) != len(raw)):
            raise ValueError("Stale or incomplete response")
        return raw


def one(node, selector):
    items = node.select(selector)
    if len(items) != 1:
        raise ValueError("Missing or ambiguous " + selector)
    return items[0]


def document(raw, url):
    html = raw.decode("utf-8", errors="strict")
    if any(closing not in html for closing in ("</html>", "</main>", "</article>")):
        raise ValueError("Truncated notice")
    page = BeautifulSoup(html, "html.parser")
    if one(page, 'link[rel="canonical"]').get("href") != url:
        raise ValueError("Unexpected canonical URL")
    main = one(page, "main")
    if main.select("article script, iframe") or html.count("</article>") != len(page.select("article")):
        raise ValueError("Ambiguous article content")
    return main


def digest(node):
    return sha256(str(node).encode("utf-8")).hexdigest()


def snapshot(read=fetch):
    started = datetime.now(timezone.utc)
    raw = read(INDEX)
    main = document(raw, INDEX)
    cards = main.select("article")
    if main.select("script"):
        raise ValueError("Unexpected index script")
    if one(main, "h1").get_text(strip=True) != "Company" or not 13 <= len(cards) <= 30:
        raise ValueError("Incomplete or unknown company index layout")
    entries = {}
    for card in cards:
        link = one(card, "h5 a[href]")
        title = link.get_text(strip=True)
        dates = re.findall(r"(?<!\d)\d\d\.\d\d\.\d\d(?!\d)", card.get_text("|", strip=True))
        if not title or len(dates) != 1 or not ARTICLE.fullmatch(link["href"]):
            raise ValueError("Invalid notice title, date or URL")
        url = "https://hw.online" + link["href"]
        if url == INDEX or url in entries:
            raise ValueError("Duplicate or recursive notice")
        entries[url] = (title, datetime.strptime(dates[0], "%d.%m.%y").date())
    if set(a["href"] for a in main.select("a[href]") if ARTICLE.fullmatch(a["href"])
           and a["href"] != "/company-news/success-stories/" and "https://hw.online"+a["href"] != INDEX) - {u.removeprefix("https://hw.online") for u in entries}:
        raise ValueError("Unclassified notice links")

    def article(url):
        body = read(url)
        heading = one(document(body, url), "h1")
        node = heading.find_parent("article")
        title, date = entries[url]
        if (node is None or heading.get_text(strip=True) != title or
                one(node, "time").get_text(strip=True) != date.strftime("%d.%m.%Y")):
            raise ValueError("Article identity differs from the index")
        content = one(node, ".article-content")
        text = content.get_text("\n", strip=True)
        if not text or date > started.date():
            raise ValueError("Empty notice")
        for table in content.select("table"):
            rows = [row.select("td, th") for row in table.select("tr")]
            if len(rows) < 2 or not rows[0] or len(set(map(len, rows))) != 1:
                raise ValueError("Incomplete schedule table")
        return (dict(url=url, title=title, published=date.isoformat(), text=text,
                     article_sha256=digest(node)), sha256(body).hexdigest())

    with ThreadPoolExecutor(max_workers=5) as pool:
        articles, hashes = zip(*pool.map(article, entries))
    payload = dict(version=VERSION, index_sha256=digest(main), articles=list(articles))
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    if (datetime.now(timezone.utc)-started).total_seconds() > 90:
        raise ValueError("Expired notice retrieval")
    return dict(source_url=INDEX, verified=True, retrieved_utc=started.isoformat(),
                page_sha256=sha256(raw).hexdigest(), article_raw_sha256=dict(zip(entries, hashes)),
                fingerprint_version=VERSION, content_sha256=sha256(encoded.encode()).hexdigest(),
                content=payload)
