"""Fetch public publication metadata from three keyless scholarly indexes."""
from dataclasses import dataclass
from datetime import date
from html import unescape
import json
import os
import re
import subprocess
from urllib.parse import urlencode
import xml.etree.ElementTree as ET

from scripts.ci.literature_keys import ARXIV


@dataclass(frozen=True)
class Work:
    title: str
    authors: str
    date: date
    source: str
    kind: str
    identifier: str


TERMS = ("khipu", "khipus", "quipu", "quipus")
TYPES = {
    "journal-article": "journal article", "article": "article", "review": "review",
    "book": "book", "edited-book": "book", "monograph": "monograph", "book-chapter": "book chapter",
    "proceedings-article": "conference paper", "proceedings-paper": "conference paper",
    "report": "report", "dissertation": "dissertation", "preprint": "preprint",
    "posted-content": "posted work",
}


def _fetch(endpoint, params):
    env = {k: v for k, v in os.environ.items() if k.upper() not in {"GH_TOKEN", "GITHUB_TOKEN"}}
    return subprocess.run([
        "curl", "-qfsS", "--proto", "=https", "--retry", "2", "--retry-delay", "3",
        "--max-time", "35", "--max-filesize", "12582912",
        "--user-agent", "KhipuResearch/0.2 (https://github.com/storozhukkk/khipu-research)",
        endpoint + "?" + urlencode(params),
    ], check=True, capture_output=True, env=env, timeout=120).stdout


def _text(value):
    text = re.sub("<[^>]*>", " ", unescape(value or ""))
    return " ".join(re.sub(r"(?:https?://|www\.)\S+", "", text, flags=re.I).split())


def _authors(names):
    names = [clean for name in names if (clean := _text(name))]
    if not names:
        return "Not listed"
    return ", ".join(names[:5]) + (", et al." if len(names) > 5 else "")


def _doi(value):
    identifier = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", (value or "").strip().lower())
    if re.fullmatch(r"10\.[0-9]{4,9}/[-a-z0-9._;()/:+]+", identifier):
        return re.sub(rf"^(10\.48550/arxiv\.{ARXIV})v[0-9]+$", r"\1", identifier)
    return ""


def _arxiv_doi(url):
    match = re.fullmatch(rf"https?://arxiv\.org/abs/({ARXIV})(?:v[0-9]+)?", (url or "").lower())
    return "10.48550/arxiv." + match[1] if match else ""


def _kind(kind, identifier):
    if identifier.startswith("10.5281/zenodo."):
        return "repository record"
    if identifier.startswith("10.48550/arxiv."):
        return "preprint"
    return TYPES[kind]


def _crossref_date(row):
    # Earlier online publications should not be reported again on the print date.
    days = []
    for field in ("published", "published-online", "published-print", "issued"):
        for parts in row.get(field, {}).get("date-parts", []):
            if len(parts) == 3:
                days.append(date(*parts))
    return min(days, default=None)


def crossref(start, end):
    response = json.loads(_fetch("https://api.crossref.org/works", {
        "query.title": " ".join(TERMS), "rows": 100,
        "filter": f"from-pub-date:{start},until-pub-date:{end}",
        "select": "title,author,published,published-online,published-print,type,DOI,issued",
    }))
    if response["status"] != "ok":
        raise ValueError("Crossref query failed")
    results = response["message"]
    if results["total-results"] > len(results["items"]):
        raise ValueError("Incomplete Crossref results. Shorten the date range.")
    works = []
    for row in results["items"]:
        day = _crossref_date(row)
        title = _text((row.get("title") or [""])[0])
        identifier = _doi(row.get("DOI"))
        if title and identifier and row.get("type") in TYPES and day and start <= day <= end:
            authors = _authors(a.get("name") or f"{a.get('given') or ''} {a.get('family') or ''}"
                               for a in row.get("author", []))
            works.append(Work(title, authors, day, "Crossref", _kind(row["type"], identifier), identifier))
    return works


def openalex(start, end):
    response = json.loads(_fetch("https://api.openalex.org/works", {
        "filter": f"title.search:{'|'.join(TERMS)},from_publication_date:{start},to_publication_date:{end}",
        "sort": "publication_date:desc", "per_page": 100,
        "select": "id,doi,title,publication_date,type,primary_location,authorships",
    }))
    if response["meta"]["count"] > len(response["results"]):
        raise ValueError("Incomplete OpenAlex results. Shorten the date range.")
    works = []
    for row in response["results"]:
        title = _text(row.get("title"))
        if not title or row.get("type") not in TYPES or not row.get("publication_date"):
            continue
        day = date.fromisoformat(row["publication_date"])
        landing = (row.get("primary_location") or {}).get("landing_page_url")
        identifier = _doi(row.get("doi")) or _arxiv_doi(landing)
        if not identifier and re.fullmatch(r"https://openalex\.org/W[0-9]+", row.get("id") or ""):
            identifier = row["id"]
        if identifier and start <= day <= end:
            authors = _authors(a["author"].get("display_name") for a in row.get("authorships", []))
            works.append(Work(title, authors, day, "OpenAlex", _kind(row["type"], identifier), identifier))
    return works


def arxiv(start, end):
    feed = ET.fromstring(_fetch("https://export.arxiv.org/api/query", {
        "search_query": " OR ".join("ti:" + t for t in TERMS),
        "sortBy": "submittedDate", "sortOrder": "descending", "max_results": 100,
    }))
    entries = feed.findall("{*}entry")
    days, works = [], []
    for row in entries:
        identifier = _arxiv_doi(row.findtext("{*}id"))
        if not identifier:  # The API can return an error entry with HTTP 200.
            raise ValueError("Invalid arXiv entry or error feed")
        day = date.fromisoformat(row.findtext("{*}published", "")[:10])
        days.append(day)
        title = _text(row.findtext("{*}title"))
        if title and start <= day <= end:
            authors = _authors(a.findtext("{*}name") for a in row.findall("{*}author"))
            works.append(Work(title, authors, day, "arXiv", "preprint", identifier))
    # The query spans all years. Only require coverage through the start date.
    if int(feed.findtext("{*}totalResults", "")) > len(entries) and (not days or min(days) >= start):
        raise ValueError("Incomplete arXiv results in the requested date range.")
    return works


SOURCES = {"Crossref": crossref, "arXiv": arxiv, "OpenAlex": openalex}
