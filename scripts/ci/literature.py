"""Find recent khipu literature and open bounded, deduplicated review issues."""
import argparse
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
from html import unescape
import json
import os
from pathlib import Path
import re
import subprocess
import time
import unicodedata
from urllib.parse import quote
from xml.etree.ElementTree import ParseError

from scripts.ci.literature_keys import ARXIV, keys, known
from scripts.ci.literature_sources import SOURCES, Work
from scripts.ci.summary import _text

ROOT = Path(__file__).resolve().parents[2]
REPO = "storozhukkk/khipu-research"
FIRST = date(2026, 12, 1)
LIMIT = 6
LABEL = "literature"
TERM = re.compile(r"\b(?:khi|qui)pus?\b", re.I)
CONTEXT = re.compile(
    r"\b(?:andes|andean\w*|andin\w*|incans?|incas?|inkas?|tawantinsuyu|cusco|cuzco|"
    r"puruchuco|yupanas?|huanuco|paracas|ica|santa valley|khipukamayuq\w*|"
    r"cords?|cuerdas?|cordoes|hilos?|knots?|nudos?|pendants?|textiles?|transcriptions?|"
    r"accounting|contabilidad|decipher\w*|desciframiento|escritura|"
    r"khipu (?:field guide|repository|corpus|records?|code|archive|collections?))\b"
)
ID = re.compile(r"10\.[0-9]{4,9}/[-a-zA-Z0-9._;()/:+]+|https://openalex\.org/W[0-9]+")


def clean(text):
    # Index metadata is untrusted. Never forward HTML, mentions or live URLs.
    text = re.sub(r"<[^>]*>", " ", unescape(text))
    text = "".join(" " if unicodedata.category(c).startswith("C") else c for c in text)
    text = re.sub(r"\b(?:https?://|www\.)\S+", "", text, flags=re.I)
    return " ".join(text.replace("@", "＠").replace("#", "＃").split())


def relevant(title):
    folded = unicodedata.normalize("NFKD", title.casefold())
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    return bool(TERM.search(folded) and CONTEXT.search(folded))


def link(identifier):
    if not ID.fullmatch(identifier) or len(identifier) > 250 or "--" in identifier:
        raise ValueError("Invalid publication identifier")
    if identifier.startswith("https://openalex.org/"):
        return identifier
    arxiv = re.fullmatch(rf"10\.48550/arxiv\.({ARXIV})", identifier, re.I)
    if arxiv:
        return "https://arxiv.org/abs/" + arxiv[1]
    return "https://doi.org/" + quote(identifier, safe="/.")


def window(today):
    return max(FIRST, today - timedelta(days=29)), today


def select(works, seen, today):
    """Prefer the primary index over aggregator copies, then review the oldest first."""
    start, end = window(today)
    groups = []
    for work in works:
        if not (start <= work.date <= end and relevant(work.title)):
            continue
        link(work.identifier)
        identities = keys(work.title, work.identifier)
        # An aggregator can connect two earlier records by sharing a title
        # with the preprint and a DOI with the published version.
        matches = [i for i, (_, group) in enumerate(groups) if group & identities]
        if not matches:
            groups.append((work, identities))
            continue
        first = groups[matches[0]][1]
        first.update(identities)
        for index in reversed(matches[1:]):
            first.update(groups.pop(index)[1])
    fresh = [work for work, group in groups if not group & seen]
    return sorted(fresh, key=lambda w: (w.date, w.identifier))


def github(path, fields=None):
    command = ["gh", "api", f"repos/{REPO}/{path}"]
    if fields is None:
        return json.loads(subprocess.check_output(command))
    return json.loads(subprocess.check_output(
        command + ["--method", "POST", "--input", "-"], input=json.dumps(fields).encode()
    ))


def records(path):
    pages = subprocess.check_output(["gh", "api", "--paginate", "--slurp",
                                     f"repos/{REPO}/{path}"])
    return [item for page in json.loads(pages) for item in page]


def issue(work):
    # Only title-based review prompts. No abstract or claims about validity.
    target = work.title.casefold()
    studies = f"https://github.com/{REPO}/blob/main/experiments"
    if re.search(r"colou?r|palett|dye|te[nñ]ido", target):
        followup = (f"Compare the color coding and controls with [E02]({studies}/E02.md). "
                    "Could recorder, site or position explain the pattern?")
    elif re.search(r"nines|final digits?|benford", target):
        followup = ("Check how missing and broken cords enter the final-digit distribution. "
                    "Does the pattern survive when each physical object gets equal weight?")
    elif re.search(r"curadur|repository|catalogu?e?|inventor", target):
        followup = (f"Compare the source edition and record identifiers with [E03]({studies}/E03.md). "
                    "Which discrepancies could be checked against an independent inventory?")
    elif "as143" in target and "as149" in target:
        followup = (f"Compare the groups and source editions with [A17](https://github.com/{REPO}"
                    "/blob/main/catalog/ai.csv). Is this an independent observation or a new analysis "
                    "of the same cords? Check how many candidate groupings were tested.")
    elif re.search(r"\bsum|puruchuco|numeric|numéric|count", target):
        followup = (f"Compare counting rules with [E01]({studies}/E01.md). "
                    "Check which cords were eligible and how zeros and damage were treated.")
    else:
        followup = ("Check how the authors identify individual objects and cords across sources. "
                    "Could alternate transcriptions or related records change the result?")
    url = link(work.identifier)
    title = work.title if len(work.title) <= 220 else work.title[:219] + "…"
    body = (
        f"<!-- khipu-literature:{work.identifier} -->\n"
        "## Publication to review\n\n"
        f"**{_text(work.title)}**\n\n"
        f"- Authors · {_text(work.authors or 'Not listed')}\n"
        f"- Indexed by {_text(work.source)} · {_text(work.kind)} · {work.date.isoformat()}\n"
        f"- [Open the publication record]({url})\n\n"
        "This automated lead is based on title and metadata. The study and its review status "
        "have not been assessed.\n\n"
        "## Review checklist\n\n"
        "- [ ] Read the original work and check the version, publication status and source terms.\n"
        f"- [ ] Check the [catalogue](https://github.com/{REPO}/tree/main/catalog) for related "
        "claims, earlier versions and reused observations.\n"
        f"- [ ] {followup}\n"
        "- [ ] Record the evidence, limitations and a falsifiable next test in a PR, "
        "or close this issue with the reason for exclusion."
    )
    return {"title": "[Literature] " + title, "body": body, "labels": [LABEL]}


def summary(message):
    print(message)
    if "GITHUB_STEP_SUMMARY" in os.environ:
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as stream:
            print(message + "\n", file=stream)


def scan(today):
    start, end = window(today)
    summary(f"## Literature review · {start} to {end} UTC")
    works, successes = [], 0
    for name, load in SOURCES.items():
        try:
            results = load(start, end)
            batch = []
            for item in results:
                try:
                    link(item.identifier)
                except ValueError:
                    print(f"::warning::{name} skipped an unsupported publication identifier")
                    continue
                batch.append(Work(clean(item.title)[:600].rstrip(), clean(item.authors)[:320].rstrip(),
                                  item.date, name, clean(item.kind)[:80].rstrip(), item.identifier))
        except (OSError, ValueError, KeyError, TypeError, AttributeError, ParseError,
                subprocess.SubprocessError) as error:
            # Never include a remote error body or credentials in an Actions command.
            print(f"::warning::{name} unavailable ({type(error).__name__})")
            summary(f"- {name} unavailable. Coverage is incomplete.")
            continue
        successes += 1
        works.extend(batch)
        summary(f"- {name} · {len(batch)} eligible by date and publication type")
    if not successes:
        raise SystemExit("All literature sources failed. No issues will be created.")

    seen = known(ROOT, records("issues?state=all&per_page=100"))
    candidates = select(works, seen, today)
    ambiguous = [w for w in works if TERM.search(w.title) and not relevant(w.title)]
    summary(f"**New candidates · {len(candidates)}**")
    for item in candidates:
        summary(f"- {item.date} · {item.source} · [{_text(item.title)}]({link(item.identifier)})")
    if len(candidates) > LIMIT:
        summary(f"Only the first {LIMIT} are eligible this run. The next scan checks the window again.")
    if ambiguous:
        summary("### Ambiguous titles · no issue")
        for item in ambiguous[:10]:
            summary(f"- [{_text(item.title)}]({link(item.identifier)})")
    if "GITHUB_OUTPUT" in os.environ:
        data = [asdict(w) | {"date": w.date.isoformat()} for w in candidates[:LIMIT]]
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf8") as output:
            print("candidates=" + json.dumps(data, ensure_ascii=True), file=output)


def open_reviews(today):
    event = os.environ.get("GITHUB_EVENT_NAME")
    if (os.environ.get("GITHUB_REPOSITORY") != REPO or os.environ.get("GITHUB_REF") != "refs/heads/main"
            or event not in ("schedule", "workflow_dispatch")):
        raise ValueError("Only main in the upstream repository may create literature issues")
    if event == "workflow_dispatch":
        payload = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())
        if payload.get("inputs", {}).get("create_issues") != "true":
            raise ValueError("Manual runs default to preview only")
    if github("git/ref/heads/main")["object"]["sha"] != os.environ["GITHUB_SHA"]:
        raise SystemExit("A newer revision of main is available. Rerun the monitor.")

    batch = json.loads(os.environ["CANDIDATES"])
    if not isinstance(batch, list) or len(batch) > LIMIT:
        raise ValueError("Unexpected batch size")
    works = []
    for record in batch:
        work = Work(**(record | {"date": date.fromisoformat(record["date"])}))
        if (work.source not in SOURCES or not all(clean(s) == s for s in
                                                   (work.title, work.kind, work.authors))):
            raise ValueError("Unexpected publication metadata")
        works.append(work)
    # The scan and write jobs run separately. Check closed and open issues
    # again immediately before writing, including on a retry of this job.
    reviews = select(works, known(ROOT, records("issues?state=all&per_page=100")), today)
    summary(f"## Opening {len(reviews)} literature reviews")
    if reviews and not any(item["name"] == LABEL for item in records("labels?per_page=100")):
        github("labels", {"name": LABEL, "color": "17675E",
                          "description": "New research awaiting source and evidence review"})
    for index, work in enumerate(reviews):
        if index:
            time.sleep(2)
        result = github("issues", issue(work))
        summary(f"- [Issue #{result['number']}]({result['html_url']}) · {_text(work.title)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--open-reviews", action="store_true", help="Write job for GitHub Actions only")
    args = parser.parse_args()
    today = datetime.now(timezone.utc).date()
    if args.open_reviews:
        open_reviews(today)
    else:
        scan(today)


if __name__ == "__main__":
    main()
