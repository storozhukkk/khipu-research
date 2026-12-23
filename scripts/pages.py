"""Build the public dashboard in dist/pages/ with python -m scripts.pages."""
import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess

from scripts import catalog_page
from scripts.charts import study_data
from scripts.ci.validate import validate

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ("index.html", "style.css", "locale.js", "app.js", "mark.svg",
          "cleveland.jpg", "dallas.jpg", "social-card.jpg")
DICTIONARIES = ("interface", "welcome", "about", "roadmap", "studies", "numbers", "meaning", "ai")
OUTPUTS = (*ASSETS, "data.json", "i18n.json")
FIELDS = ("id", "title", "outcome", "sources", "baseline", "limitation",
          "implementation", "verification", "reports", "plan", "forecast")


def public_file(root, name):
    path = root / name
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"Expected a regular file at {name}")
    return path


def read_json(root, name):
    return json.loads(public_file(root, name).read_text(encoding="utf8"))


def translations(root):
    """Only publish the named dictionaries. Keys are the original English text."""
    messages = {}
    for name in DICTIONARIES:
        for source, pair in read_json(root, f"site/i18n/{name}.json").items():
            if (not source.strip() or not isinstance(pair, list) or len(pair) != 3
                    or not all(isinstance(s, str) and s.strip() for s in pair)):
                raise ValueError(f"Expected Russian, Ukrainian and Spanish translations for {source!r}")
            slots = sorted(re.findall(r"{\w+}", source))
            if any(sorted(re.findall(r"{\w+}", text)) != slots for text in pair):
                raise ValueError(f"Changed translation placeholders for {source!r}")
            if messages.setdefault(source, pair) != pair:
                raise ValueError(f"Conflicting translations for {source!r}")
    return messages


def rows(root, name):
    with public_file(root, name).open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream, strict=True)


def roadmap(root):
    """Publish reviewed questions and task links. Check availability on GitHub."""
    register = read_json(root, "research/directions.json")

    def fields(row, names):
        if not isinstance(row, dict) or set(row) != set(names.split()):
            raise ValueError(f"Expected roadmap fields {names}")

    def text(row, key):
        if not isinstance(row[key], str) or not row[key].strip():
            raise ValueError(f"Missing roadmap {key}")
        return row[key]

    fields(register, "directions tasks")
    if (not isinstance(register["directions"], list) or not register["directions"]
            or not isinstance(register["tasks"], list)):
        raise ValueError("Expected roadmap directions and tasks")
    tasks, linked, ids = set(), set(), set()
    for task in register["tasks"]:
        fields(task, "number title type")
        text(task, "title")
        number = task["number"]
        if type(number) is not int or number <= 0 or number in tasks or task["type"] not in ("source", "experiment"):
            raise ValueError(f"Invalid or duplicate roadmap task {number}")
        tasks.add(number)
    for entry in register["directions"]:
        fields(entry, "id question status finding next evidence issues")
        code = text(entry, "id")
        if not re.fullmatch("[A-Z][0-9]+", code) or code in ids:
            raise ValueError(f"Invalid or duplicate direction {code}")
        ids.add(code)
        for key in ("question", "finding", "next"):
            text(entry, key)
        if entry["status"] not in ("open", "needs-data", "blocked", "exhausted", "resolved"):
            raise ValueError(f"Invalid direction status for {code}")
        issues = entry["issues"]
        if (not isinstance(issues, list) or any(type(n) is not int or n not in tasks for n in issues)
                or len(issues) != len(set(issues))):
            raise ValueError(f"Invalid task reference for {code}")
        linked.update(issues)
        if not isinstance(entry["evidence"], list) or not entry["evidence"]:
            raise ValueError(f"Missing roadmap evidence for {code}")
        for item in entry["evidence"]:
            fields(item, "path level")
            path = text(item, "path")
            if not re.fullmatch(r"experiments/E[0-9]+\.md|docs/[a-z0-9_-]+\.md|theories/(current|failed)/README\.md|"
                                r"catalog/(numbers|meaning|ai)\.csv|SOURCES\.md|DISCOVERY_REVIEWS\.md", path):
                raise ValueError(f"Invalid public evidence path for {code}")
            public_file(root, path)
            if item["level"] not in ("proposal", "candidate", "exploratory", "tested", "replicated", "withdrawn"):
                raise ValueError(f"Invalid evidence level for {code}")
    if tasks != linked:
        raise ValueError(f"Unlinked roadmap tasks {sorted(tasks - linked)}")
    return register


def studies(root):
    for spec in sorted(validate(root), key=lambda s: int(s["id"][1:])):
        public_file(root, f"experiments/{spec['id']}.json")
        report = read_json(root, spec["reports"][0])
        item = {key: spec[key] for key in FIELDS if key in spec}
        item.update(study_data(spec, report))
        yield item


def catalog(root):
    for topic in catalog_page.TOPICS:
        for row in rows(root, f"catalog/{topic}.csv"):
            if topic == "ai":
                status = "work"
                title = row["work"]
                scope = " · ".join((row["authors"], row["year"], row["kind"]))
                parts = [["Method", row["method"]], ["Reported findings", row["result"]],
                         ["Limitations", row["limitation"]]]
                links = [["Study", row["url"]]]
                if row["code_url"] and row["code_url"] != row["url"]:
                    links.append(["Code", row["code_url"]])
            else:
                status, title, scope = row["status"], row["claim"], row["scope"]
                parts = [["Supporting evidence", row["support"]],
                         ["Limitations and objections", row["challenge"]],
                         ["How to test it", row["test"]]]
                links = [[f"Source {i}", url] for i, url in enumerate(row["sources"].split(), 1)]
            for label, url in links:
                catalog_page.link(url, label)  # Apply the offline catalogue's HTTPS checks.
            yield dict(topic=topic, id=row["id"], status=status, title=title,
                       scope=scope, parts=parts, links=links)


def ur006(root):
    forecasts = {}
    for row in rows(root, "experiments/E04-forecast.csv"):
        pair = int(row["pair"])
        if pair in forecasts:
            raise ValueError(f"Duplicate UR006 forecast for pair {pair}")
        forecasts[pair] = {key: int(row[key]) for key in ("figure_loop", "predicted_loop")}
    for row in rows(root, "reports/ur006.csv"):
        if row.pop("source") == "S01":
            observed = {key: int(value) for key, value in row.items()}
            yield observed | forecasts.pop(observed["pair"])
    if forecasts:
        raise ValueError(f"Missing UR006 observations for pairs {sorted(forecasts)}")


def dashboard(root, revision="local", updated=None, run_id=""):
    progress = read_json(root, "assets/progress.json")
    return {
        "revision": revision,
        "updated": updated or progress["updated"],
        "runId": run_id,
        "inventory": read_json(root, "reports/inventory.json"),
        "progress": progress,
        "roadmap": roadmap(root),
        "studies": list(studies(root)),
        "catalog": list(catalog(root)),
        "puruchuco": [
            {key: value if key == "edition" else int(value) for key, value in row.items()}
            for row in rows(root, "reports/puruchuco.csv")
        ],
        "ur006": list(ur006(root)),
    }


def build(root, revision="local", updated=None, run_id=""):
    root = root.resolve()
    output = root / "dist" / "pages"
    if output.resolve() != output:
        raise ValueError("Refusing to publish through a dist link")
    output.mkdir(parents=True, exist_ok=True)
    for path in output.iterdir():
        if (path.name not in OUTPUTS or path.is_symlink()
                or not path.is_file() or path.stat().st_nlink != 1):
            raise ValueError(f"Unexpected file in dist/pages: {path.name}")
    files = {name: public_file(root, f"site/{name}").read_bytes() for name in ASSETS}
    data = dashboard(root, revision, updated, run_id)
    files["data.json"] = json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf8")
    files["i18n.json"] = json.dumps(translations(root), ensure_ascii=False).encode("utf8")
    for name, content in files.items():
        (output / name).write_bytes(content)


def main():
    revision = os.getenv("GITHUB_SHA", "HEAD")
    if revision == "HEAD" and not (ROOT / ".git").exists():
        build(ROOT)
        return
    if revision != "HEAD" and not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("Expected a full GitHub commit SHA")
    sha, timestamp = subprocess.check_output(
        ["git", "show", "-s", "--format=%H %ct", revision], cwd=ROOT, text=True
    ).split()
    updated = datetime.fromtimestamp(int(timestamp), timezone.utc).date().isoformat()
    build(ROOT, sha, updated, os.getenv("GITHUB_RUN_ID", ""))


if __name__ == "__main__":
    main()
