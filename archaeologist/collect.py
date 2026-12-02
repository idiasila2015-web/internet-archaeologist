"""Collecteur prudent (module M02) : API publiques et flux autorisés, débit limité, déduplication.

Les contenus collectés sont des DONNÉES non fiables : ils ne sont jamais interprétés comme des instructions.
"""

import datetime as dt
import gzip
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET

from .db import now_iso
from .text import clean_html, fingerprint

REPO = os.environ.get("GITHUB_REPOSITORY", "idiasila2015-web/internet-archaeologist")
USER_AGENT = f"InternetArchaeologist/1.0 (+https://github.com/{REPO})"
DELAY_SECONDS = 1.5
EXCERPT_CHARS = 700
_last_request = [0.0]


def fetch(url, headers=None, retries=2):
    """GET poli : User-Agent identifié, pause entre requêtes, reprise limitée sur 429/5xx."""
    h = {"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"}
    h.update(headers or {})
    for attempt in range(retries + 1):
        wait = DELAY_SECONDS - (time.time() - _last_request[0])
        if wait > 0:
            time.sleep(wait)
        _last_request[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=25) as r:
                data = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    data = gzip.decompress(data)
                return data.decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                time.sleep(10 * (attempt + 1))
                continue
            raise
        except urllib.error.URLError:
            if attempt < retries:
                time.sleep(5 * (attempt + 1))
                continue
            raise


def iso_from_ts(ts):
    return dt.datetime.fromtimestamp(int(ts), dt.timezone.utc).replace(microsecond=0).isoformat()


def iso_from_any(s):
    if not s:
        return None
    s = s.strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S.%f%z", "%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S %Z"):
        try:
            d = dt.datetime.strptime(s.replace("Z", "+00:00"), fmt)
            if d.tzinfo is None:
                d = d.replace(tzinfo=dt.timezone.utc)
            return d.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat()
        except ValueError:
            pass
    return None


def first_run(source):
    return not source["last_run"]


def since_ts(source, cfg):
    """Collecte incrémentale : depuis la dernière réussite (avec recouvrement) ; sinon historique de N jours."""
    if source["last_run"] and source["last_status"] == "ok":
        last = dt.datetime.fromisoformat(source["last_run"])
        return int((last - dt.timedelta(hours=2)).timestamp())
    days = cfg.get("backfill_days", 30)
    return int((dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).timestamp())


def page_count(source, cfg):
    if source["last_run"] and source["last_status"] == "ok":
        return cfg.get("pages", 1)
    return max(cfg.get("pages", 1), cfg.get("backfill_pages", 1))


# ---------------------------------------------------------------- collecteurs

def collect_hn_algolia(source, cfg):
    since = since_ts(source, cfg)
    base = cfg["url"]
    queries = cfg.get("queries") or [None]
    items = []
    hits = []
    for q in queries:
        for page in range(page_count(source, cfg)):
            url = f"{base}&numericFilters=created_at_i>{since}&page={page}"
            if q:
                url += "&query=" + urllib.parse.quote(q)
            data = json.loads(fetch(url))
            hits.extend(data.get("hits", []))
            if page + 1 >= data.get("nbPages", 0):
                break
    for h in hits:
            oid = h.get("objectID")
            if not oid:
                continue
            hn_link = f"https://news.ycombinator.com/item?id={oid}"
            title = h.get("title") or ""
            text = clean_html(h.get("story_text") or h.get("comment_text") or "")
            if h.get("comment_text"):
                # Pour un commentaire, le besoin est dans le texte, pas dans le titre de la discussion.
                cut = text[:120].rsplit(" ", 1)[0] if len(text) > 120 else text
                title = cut + ("…" if len(text) > 120 else "")
            items.append({
                "url": hn_link,
                "link": h.get("url") or hn_link,
                "title": clean_html(title),
                "text": text,
                "author": h.get("author"),
                "published_at": iso_from_ts(h["created_at_i"]) if h.get("created_at_i") else iso_from_any(h.get("created_at")),
                "popularity": (h.get("points") or 0) + (h.get("num_comments") or 0),
            })
    return items


def collect_stackexchange(source, cfg):
    since = since_ts(source, cfg)
    questions = []
    for page in range(1, page_count(source, cfg) + 1):
        url = ("https://api.stackexchange.com/2.3/questions?order=desc&sort=creation&pagesize=100"
               f"&fromdate={since}&site={cfg['site']}&filter=withbody&page={page}")
        data = json.loads(fetch(url))
        questions.extend(data.get("items", []))
        if data.get("backoff"):
            time.sleep(int(data["backoff"]))
        if not data.get("has_more"):
            break
    items = []
    for q in questions:
        items.append({
            "url": q["link"],
            "link": q["link"],
            "title": clean_html(q.get("title")),
            "text": clean_html(q.get("body")),
            "author": (q.get("owner") or {}).get("display_name"),
            "published_at": iso_from_ts(q["creation_date"]),
            "popularity": max(0, q.get("score", 0)) + q.get("answer_count", 0),
            "extra": " ".join(q.get("tags", [])),
        })
    return items


def collect_github_search(source, cfg):
    since = dt.datetime.fromtimestamp(since_ts(source, cfg), dt.timezone.utc).strftime("%Y-%m-%d")
    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    items = []
    for q in cfg.get("queries", []):
        query = f"{q} created:>={since} stars:>=3"
        url = cfg["url"] + "?" + urllib.parse.urlencode({"q": query, "sort": "stars", "order": "desc", "per_page": 30})
        data = json.loads(fetch(url, headers))
        for r in data.get("items", []):
            items.append({
                "url": r["html_url"],
                "link": r.get("homepage") or r["html_url"],
                "title": r["full_name"],
                "text": (r.get("description") or "") + " " + " ".join(r.get("topics") or []),
                "author": (r.get("owner") or {}).get("login"),
                "published_at": iso_from_any(r.get("created_at")),
                "popularity": r.get("stargazers_count", 0),
                "license": ((r.get("license") or {}).get("spdx_id")) or None,
                "open_source": 1,
            })
    return items


def robots_allows(url):
    parts = urllib.parse.urlsplit(url)
    rp = urllib.robotparser.RobotFileParser()
    try:
        rp.parse(fetch(f"{parts.scheme}://{parts.netloc}/robots.txt").splitlines())
    except urllib.error.HTTPError as e:
        return e.code in (404, 410)  # pas de robots.txt = pas de restriction déclarée
    return rp.can_fetch(USER_AGENT, url)


def collect_rss(source, cfg):
    if not robots_allows(cfg["url"]):
        raise PermissionError("robots.txt n'autorise pas ce flux : source ignorée")
    root = ET.fromstring(fetch(cfg["url"]))
    items = []

    def child(el, *names):
        for c in el:
            tag = c.tag.split("}")[-1]
            if tag in names:
                return c
        return None

    for el in root.iter():
        if el.tag.split("}")[-1] not in ("item", "entry"):
            continue
        t = child(el, "title")
        link_el = child(el, "link")
        link = None
        if link_el is not None:
            link = link_el.get("href") or (link_el.text or "").strip()
        if not link:
            continue
        desc = child(el, "description", "summary", "content")
        date = child(el, "pubDate", "published", "updated")
        author = child(el, "author", "creator")
        if author is not None and len(author):
            name = child(author, "name")
            author_name = name.text if name is not None else None
        else:
            author_name = author.text if author is not None else None
        items.append({
            "url": link,
            "link": link,
            "title": clean_html(t.text if t is not None else ""),
            "text": clean_html(desc.text if desc is not None else ""),
            "author": author_name,
            "published_at": iso_from_any(date.text if date is not None else None) or now_iso(),
            "popularity": 0,
        })
    return items


COLLECTORS = {
    "hn_algolia": collect_hn_algolia,
    "stackexchange": collect_stackexchange,
    "github_search": collect_github_search,
    "rss": collect_rss,
}


def store(conn, source_id, items, default_lang=None):
    """Insère les nouveaux documents ; doublons écartés par URL et par empreinte de contenu."""
    new = 0
    for it in items:
        if not it.get("url") or not (it.get("title") or it.get("text")):
            continue
        text = it.get("text") or ""
        excerpt = (text[:EXCERPT_CHARS] + "…") if len(text) > EXCERPT_CHARS else text
        if it.get("extra"):
            excerpt = f"{excerpt} [{it['extra']}]"
        fp = fingerprint(it.get("title"), text)
        cur = conn.execute(
            """INSERT OR IGNORE INTO documents(source_id, url, link, title, excerpt, author, published_at, collected_at,
                   fingerprint, popularity, license, open_source)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (source_id, it["url"], it.get("link"), (it.get("title") or "")[:300], excerpt, it.get("author"),
             it.get("published_at") or now_iso(), now_iso(), fp, it.get("popularity", 0),
             it.get("license"), it.get("open_source", 0)),
        )
        new += cur.rowcount
    conn.commit()
    return new


def due(source, force=False):
    if source["status"] != "active":
        return False
    if force or not source["last_run"]:
        return True
    last = dt.datetime.fromisoformat(source["last_run"])
    return dt.datetime.now(dt.timezone.utc) - last >= dt.timedelta(hours=source["frequency_hours"] or 24) - dt.timedelta(minutes=20)


def run_source(conn, source, cfg):
    items = COLLECTORS[source["type"]](source, cfg)
    return store(conn, source["id"], items)
