"""Match publication candidates against catalogue sources and past review issues."""
import csv
from html import unescape
from pathlib import Path
import re
import unicodedata
from urllib.parse import unquote


ARXIV = r"(?:\d{4}\.\d{4,5}|[a-z][a-z0-9.-]*/\d{7})"
IDENTIFIER = re.compile(
    rf"\b(?:arxiv\.org/(?:abs|pdf)/|arxiv:\s*|10\.48550/arxiv\.)(?P<arxiv>{ARXIV})(?:v\d+)?\b"
    r"|\bzenodo\.org/records?/(?P<zenodo>\d+)\b"
    r"|\bopenalex\.org/(?P<openalex>W\d+)\b"
    r'|\b(?P<doi>10\.\d{4,9}/[^\s<>"?#\]|]+)', re.I,
)
PREFIX = re.compile(r"^\[literature\]\s*", re.I)
MARKER = re.compile(r"<!--\s*khipu-literature:\s*(\S+?)\s*-->", re.I)


def _identifiers(text):
    for match in IDENTIFIER.finditer(unquote(text)):
        if match["arxiv"]:
            yield "doi:10.48550/arxiv." + match["arxiv"].lower()
        elif match["zenodo"]:
            yield "doi:10.5281/zenodo." + match["zenodo"]
        elif match["openalex"]:
            yield "openalex:" + match["openalex"].lower()
        else:
            doi = match["doi"].lower().rstrip(".,;:'")
            # Discard Markdown link delimiters but keep balanced parentheses inside a DOI.
            if doi.endswith(")") and doi.count(")") > doi.count("("):
                doi = doi[:-1]
            yield "doi:" + doi


def keys(title: str, doi: str) -> set[str]:
    """Return alternative identities for a work, treating arXiv revisions as one study."""
    result = set(_identifiers(doi))
    text = unicodedata.normalize("NFKD", unescape(title).casefold())
    text = "".join(c for c in text if not unicodedata.combining(c))
    normalized = " ".join(re.findall(r"[^\W_]+", text))
    if normalized:
        result.add("title:" + normalized)
    return result


def known(root: Path, issues: list[dict]) -> set[str]:
    """Include closed reviews so that editorial decisions survive subsequent scans."""
    seen = set()
    for name in ("ai", "numbers", "meaning"):
        with (root / "catalog" / f"{name}.csv").open(encoding="utf-8-sig", newline="") as source:
            for row in csv.DictReader(source):
                if name == "ai":
                    seen.update(keys(row["work"], row["url"]))
                else:
                    seen.update(_identifiers(row["sources"]))
    for path in (root / "SOURCES.md", *root.glob("docs/*.md"), *root.glob("experiments/*.md")):
        seen.update(_identifiers(path.read_text(encoding="utf8")))

    for issue in issues:
        if "pull_request" in issue:
            continue
        title, body = issue["title"], issue.get("body") or ""
        seen.update(keys(PREFIX.sub("", title), title))
        # A general discussion may cite papers that still need their own review.
        marker = MARKER.search(body)
        if marker:
            seen.update(_identifiers(marker[1]))
        elif PREFIX.match(title):
            seen.update(_identifiers(body))
    return seen
