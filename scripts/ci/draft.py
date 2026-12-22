"""Prepare release files locally or refresh the managed, unpublished GitHub draft."""
import argparse
import base64
from hashlib import sha256
from http.client import HTTPSConnection
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import quote

from scripts.ci import bundle, release_notes
from scripts.ci.check_files import unique_object

REPO = "storozhukkk/khipu-research"
START = "<!-- khipu-research:generated-start -->"
END = "<!-- khipu-research:generated-end -->"
VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"


def version(root):
    # CFF uses the JSON subset of YAML so the release job needs only Python.
    citation = json.loads((root / "CITATION.cff").read_bytes(), object_pairs_hook=unique_object)
    value = citation.get("version")
    if not (isinstance(value, str) and re.fullmatch(VERSION, value)
            and citation.get("cff-version") == "1.2.0" and citation.get("title")
            and citation.get("authors") and citation.get("message")):
        raise ValueError("Expected citation metadata with a MAJOR.MINOR.PATCH version")
    return "v" + value


def github(method, path, data=None):
    upload = isinstance(data, bytes)
    host = "uploads.github.com" if upload else "api.github.com"
    headers = {"Authorization": "Bearer " + os.environ["GH_TOKEN"],
               "Accept": "application/vnd.github+json", "User-Agent": "khipu-research-ci"}
    if data is not None:
        headers["Content-Type"] = "application/octet-stream" if upload else "application/json"
        if not upload:
            data = json.dumps(data).encode()
    connection = HTTPSConnection(host, timeout=60)
    try:
        connection.request(method, f"/repos/{REPO}/{path}", data, headers)
        response = connection.getresponse()
        body = response.read()
        if response.status not in (200, 201, 204):
            raise RuntimeError(f"GitHub {method} {path} failed with HTTP {response.status}")
        return json.loads(body) if body else None
    finally:
        connection.close()


def current(api, sha):
    return api("GET", "git/ref/heads/main")["object"]["sha"] == sha


def require_unpublished(api, tag, sha):
    if not current(api, sha):
        raise ValueError("main changed during preparation, skipping further writes")
    if any(ref["ref"] == f"refs/tags/{tag}" for ref in api("GET", "git/matching-refs/tags/" + tag)):
        raise ValueError(f"Refusing to use an existing Git tag {tag}")


def identifies(release, tag):
    if release["tag_name"] == tag:
        return True
    # On retargeting a draft GitHub can return its untagged handle instead
    # of the version. The editable title is not a reliable identifier.
    if not (release.get("draft") is True and re.fullmatch(r"untagged-[0-9a-f]+", release["tag_name"])):
        return False
    section = (release.get("body") or "").partition(START)[2].partition(END)[0]
    return section.lstrip().startswith(f"Khipu Research {tag} ")


def managed(release, tag):
    if (not identifies(release, tag) or release.get("draft") is not True or release.get("published_at")
            or release["author"]["login"] != "github-actions[bot]"):
        raise ValueError(f"Refusing to change a published or unrelated release for {tag}")
    body = release.get("body") or ""
    if body.count(START) != 1 or body.count(END) != 1 or body.index(START) > body.index(END):
        raise ValueError(f"Missing or ambiguous managed section in {tag}")
    if release["tag_name"] != tag:
        section = body.partition(START)[2].partition(END)[0]
        if f"unzip khipu-research-{tag}.zip" not in section.splitlines():
            raise ValueError(f"Missing archive identity in untagged draft for {tag}")
    return release


def discover(api, tag):
    """Return the previous stable version and the unique draft, if any."""
    previous = None
    draft = None
    page = 1
    while True:
        releases = api("GET", f"releases?per_page=100&page={page}")
        for release in releases:
            name = release["tag_name"]
            if identifies(release, tag):
                if release.get("draft") is False:
                    print(f"{tag} is already published. Set the next version in CITATION.cff when ready.")
                    return None
                if draft is not None:
                    raise ValueError(f"Ambiguous drafts for {tag}")
                draft = managed(release, tag)
            elif (not release["draft"] and not release["prerelease"]
                  and re.fullmatch("v" + VERSION, name)):
                number = tuple(map(int, name[1:].split(".")))
                if number >= tuple(map(int, tag[1:].split("."))):
                    raise ValueError(f"{tag} is older than {name}")
                if previous is None or number > tuple(map(int, previous[1:].split("."))):
                    previous = name
        if len(releases) < 100:
            return previous, draft
        page += 1


def matches(asset, payload):
    return (asset.get("state") == "uploaded" and asset.get("size") == len(payload)
            and asset.get("digest") == "sha256:" + sha256(payload).hexdigest())


def update(api, tag, sha, draft, notes, files):
    """Only manage our own marked drafts. Publishing stays a manual operation."""
    require_unpublished(api, tag, sha)
    section = f"{START}\n{notes.strip()}\n{END}"
    if draft is None:
        draft = api("POST", "releases", {
            "tag_name": tag, "target_commitish": sha, "draft": True,
            "name": "Khipu Research " + tag, "body": section,
        })
    managed(draft, tag)
    path = f"releases/{draft['id']}"

    def read():
        return managed(api("GET", path), tag)

    def inventory():
        assets = {a["name"]: a for a in read()["assets"]}
        for name in files:
            for reserved in (name, "ci-pending-" + name):
                asset = assets.get(reserved)
                if asset and asset["uploader"]["login"] != "github-actions[bot]":
                    raise ValueError(f"Collision with a manually uploaded file: {reserved}")
        return assets

    # Verify every replacement before retiring any previous good file.
    # If a run was interrupted, reuse matching pending files on the next try.
    assets = inventory()
    replacements = {}
    for name, payload in files.items():
        old = assets.get(name)
        pending = "ci-pending-" + name
        staged = assets.get(pending)
        unchanged = old and matches(old, payload)
        if staged and (unchanged or not matches(staged, payload)):
            read()
            api("DELETE", f"releases/assets/{staged['id']}")
            staged = None
        if unchanged:
            continue
        if not staged:
            read()
            staged = api("POST", f"{path}/assets?name={quote(pending)}", payload)
        if not matches(staged, payload):
            raise ValueError(f"Upload verification failed for {name}")
        replacements[name] = staged["id"]

    assets = inventory()
    require_unpublished(api, tag, sha)
    # Once the swap starts, finish pinning its notes to the same revision.
    # A later main push queues its own update behind this job.
    for name, asset_id in replacements.items():
        old = assets.get(name)
        if old:
            read()
            api("DELETE", f"releases/assets/{old['id']}")
        api("PATCH", f"releases/assets/{asset_id}", {"name": name})

    latest = read()
    before, _, tail = latest["body"].partition(START)
    body = before + section + tail.partition(END)[2]
    if latest["body"] != body or latest["target_commitish"] != sha:
        api("PATCH", path, {"body": body, "target_commitish": sha, "draft": True})
    final = read()
    assets = {a["name"]: a for a in final["assets"]}
    if (final["target_commitish"] != sha or final["body"] != body
            or any(not matches(assets.get(name, {}), payload) for name, payload in files.items())):
        raise ValueError(f"Draft verification failed for {tag}")
    require_unpublished(api, tag, sha)
    return final


def prepare(root, tag, sha, run_id, summary, previous):
    notes = release_notes.render(root, tag=tag, sha=sha, run_id=run_id, summary=summary, previous=previous)
    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory).resolve()
        bundle.build(root, output, tag=tag, sha=sha, run_id=run_id, summary=summary, notes=notes)
        files = {name: (output / name).read_bytes() for name in (
            f"khipu-research-{tag}.zip", "REPRODUCIBILITY.md", "SHA256SUMS")}
    return notes, files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--update-draft", action="store_true", help="Only for verified main builds")
    args = parser.parse_args()
    root = Path.cwd()
    sha, run_id = os.environ["GITHUB_SHA"], os.environ["GITHUB_RUN_ID"]
    if (subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() != sha
            or subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=all"])):
        raise ValueError("Release notes require a clean checkout of the verified commit")
    tag = version(root)
    if not args.update_draft:
        summary = Path(os.environ["GITHUB_STEP_SUMMARY"]).read_text(encoding="utf8")
        prepare(root, tag, sha, run_id, summary, None)
        print(f"Verified the {tag} archive locally, without GitHub writes.")
        return

    if (os.environ.get("GITHUB_REPOSITORY") != REPO or os.environ.get("GITHUB_REF") != "refs/heads/main"
            or os.environ.get("GITHUB_EVENT_NAME") not in {"push", "workflow_dispatch"}):
        raise ValueError("Only main pushes or manual runs in the upstream repository can update a draft")
    if not current(github, sha):
        print("A newer main revision superseded this build.")
        return
    selected = discover(github, tag)
    if selected is None:
        return
    previous, draft = selected
    summary = base64.b64decode(os.environ["REPLAY_SUMMARY"], validate=True).decode("utf8")
    notes, files = prepare(root, tag, sha, run_id, summary, previous)
    result = update(github, tag, sha, draft, notes, files)
    print(f"Verified unpublished draft {tag} (ID {result['id']}) for {sha}. No tag created.")


if __name__ == "__main__":
    main()
