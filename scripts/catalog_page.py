"""Build the offline catalogue from the three editorial CSV files."""
import argparse
import csv
import re
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1] / "catalog"
TOPICS = {
    "numbers": ("N", "Numbers and accounting"),
    "meaning": ("M", "Signs and culture"),
    "ai": ("A", "AI and computational methods"),
}
STATES = {
    "documented": "Documented",
    "supported": "Supported",
    "open": "Open question",
    "contested": "Contested",
    "disfavored": "Evidence against",
    "work": "Reported by authors",
}


def link(url, label):
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
            or "\\" in url or re.search(r"[\s\x00-\x1f]", url)):
        raise ValueError(f"Invalid source URL: {url!r}")
    host = parsed.hostname.removeprefix("www.")
    return (f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">'
            f'{escape(label)} · {escape(host)} ↗</a>')


def card(topic, state, row):
    key = row["id"]
    if topic == "ai":
        title = row["work"]
        scope = " · ".join([row["authors"], row["year"], row["kind"]])
        parts = [("Method", row["method"]), ("Reported findings", row["result"]),
                 ("Limitations", row["limitation"])]
        links = [link(row["url"], "Study")]
        if row["code_url"] and row["code_url"] != row["url"]:
            links.append(link(row["code_url"], "Code"))
        category = "Research project"
    else:
        title, scope = row["claim"], row["scope"]
        parts = [("Supporting evidence", row["support"]), ("Limitations and objections", row["challenge"]),
                 ("How to test it", row["test"])]
        links = [link(url, f"Source {i}") for i, url in enumerate(row["sources"].split(), 1)]
        category = "Observation" if state == "documented" else "Hypothesis"
    facts = "".join(f"<div><dt>{label}</dt><dd>{escape(value)}</dd></div>" for label, value in parts)
    return f"""<article id="{key}" data-topic="{topic}" data-state="{state}">
<div class="eyebrow"><a class="id" href="#{key}" title="Link to entry {key}">#{key}</a>
<span>{TOPICS[topic][1]} · {category}</span><strong>{STATES[state]}</strong></div>
<h2>{escape(title)}</h2><p class="scope">{escape(scope)}</p>
<dl>{facts}</dl><footer>{' '.join(links)}</footer></article>"""


def build():
    items = []
    topics, states = Counter(), Counter()
    ids = set()
    for topic, (prefix, _) in TOPICS.items():
        with (ROOT / f"{topic}.csv").open(encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file, strict=True):
                key = row["id"]
                if not re.fullmatch(prefix + r"[0-9]{2,}", key) or key in ids:
                    raise ValueError(f"Invalid or duplicate id: {key!r}")
                ids.add(key)
                state = "work" if topic == "ai" else row["status"]
                if state not in STATES or (state == "work") != (topic == "ai"):
                    raise ValueError(f"Invalid state for {key}")
                if None in row or any(not v.strip() for k, v in row.items() if k != "code_url"):
                    raise ValueError(f"Incomplete row: {key}")
                topics[topic] += 1
                states[state] += 1
                items.append(card(topic, state, row))
    topic_options = "".join(f'<option value="{k}">{v} ({topics[k]})</option>'
                            for k, (_, v) in TOPICS.items())
    state_options = "".join(f'<option value="{k}">{v} ({states[k]})</option>'
                            for k, v in STATES.items())
    return HEADER + f"""
<header><div class="wrap">
<div class="brand">Khipu Research <span> / </span> Catalogue</div>
<h1>Reading khipus</h1>
<p>From counting knots to reading names, each claim has a scope.
We assess the evidence for each hypothesis. Study results reflect the authors’ own reports.</p>
<div class="stats"><b>{topics['numbers'] + topics['meaning']}</b> observations and hypotheses
<b>{topics['ai']}</b> research entries</div>
</div></header>
<main class="wrap">
<noscript>All entries appear below. Enable JavaScript to filter them.</noscript>
<form role="search" hidden>
<label>Search<input type="search" id="query" autocomplete="off"
 placeholder="Puruchuco, color, A08…"></label>
<label>Topic<select id="topic"><option value="">All topics</option>{topic_options}</select></label>
<label>Status<select id="state"><option value="">All statuses</option>{state_options}</select></label>
<button type="reset">Reset</button>
</form>
<div class="info"><output aria-live="polite"></output><span>Select an entry ID to link to it.
Source links require internet access.</span></div>
<p id="empty" hidden>No matches. Shorten your search or reset the filters.</p>
""" + "\n".join(items) + END


HEADER = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Reading khipus · Khipu Research</title>
<style>
*{box-sizing:border-box}
[hidden]{display:none!important}
body{margin:0;color:#1c3331;background:#f4f2eb;font:16px/1.52 "Segoe UI",Arial,sans-serif}
.wrap{max-width:1216px;margin:auto;padding:0 clamp(16px,4vw,52px)}
header{background:#143f3c;color:#fff9e9;padding:36px 0;border-top:5px solid #d59255}
.brand,dt,label{font-size:.78rem;letter-spacing:.07em;text-transform:uppercase;font-weight:700}
.brand{color:#ffcf99}.brand span{margin:0 .6rem}
h1,h2{font-family:Georgia,"Times New Roman",serif;line-height:1.16;font-weight:normal}
h1{font-size:clamp(2.6rem,5vw,4rem);margin:20px 0 10px}
header p{max-width:740px;color:#e5efec;margin:0}
.stats,.eyebrow,.info,footer{display:flex;align-items:center;gap:8px 14px;flex-wrap:wrap}
.stats{margin-top:20px;font-size:.92rem;gap:6px}
b{color:#ffd3a5;font-size:1.1rem}b+b{margin-left:12px}
form{position:sticky;top:0;display:grid;grid-template-columns:1.3fr 1fr 1fr auto;
 gap:14px;padding:20px 0 14px;background:#f4f2eb;border-bottom:1px solid #d6d9cf}
input,select,button{display:block;margin-top:6px;border:1px solid #8e9d95;border-radius:6px;
 width:100%;background:white;color:inherit;padding:8px 10px;font:1rem "Segoe UI",Arial,sans-serif;height:44px}
label{min-width:0}
button{align-self:end;cursor:pointer;background:#1e504c;color:white;border-color:transparent;padding:0 16px}
button:hover{background:#143f3c}
:focus-visible{outline:3px solid #cd782d;outline-offset:2px}
.info{font-size:.9rem;color:#52625e;justify-content:space-between;margin:15px 0 20px}
output{font-weight:700;color:#143f3c}
article{background:#fff;border:1px solid #daded7;border-radius:10px;padding:clamp(16px,2.6vw,32px);
 margin:0 0 20px;scroll-margin-top:120px;overflow-wrap:anywhere}
article:target{outline:3px solid #cb7d3e;outline-offset:1px}
.eyebrow,footer{font-size:.9rem}
.eyebrow{color:#546962}
a{color:#075e5c;text-underline-offset:3px}
a:hover{color:#923d17}
.id{font:700 1rem Consolas,monospace}
strong{margin-left:auto;border-radius:5px;padding:4px 10px;font-size:.85rem;
 background:#ebefed;color:#374d47}
[data-state="documented"] strong{background:#d6ece8;color:#13534a}
[data-state="supported"] strong{background:#e4edd8;color:#345621}
[data-state="open"] strong{background:#e5eff8;color:#285677}
[data-state="contested"] strong{background:#fef0cd;color:#77470c}
[data-state="disfavored"] strong{background:#fae8e1;color:#8b361c}
h2{font-size:clamp(1.45rem,2.3vw,1.9rem);margin:14px 0 6px}
.scope{color:#55635d;margin:0}
dl{display:grid;grid-template-columns:repeat(3,1fr);gap:28px;margin:22px 0}
dt{color:#29625b}dd{margin:6px 0 0}
footer{border-top:1px solid #e2e7e2;padding-top:15px}
@media(max-width:900px){
 form{position:static;grid-template-columns:1fr 1fr}
 article{scroll-margin-top:12px}dl{grid-template-columns:1fr;gap:15px}
}
@media(max-width:620px){
 form{grid-template-columns:1fr;gap:9px}.stats{display:block}
 strong{margin:0}.eyebrow{gap:6px 12px}header{padding:25px 0}
}
@media print{form,.info{display:none}article{break-inside:avoid}header{background:white}
 header,header p,.brand,b{color:black}}
</style></head><body>
"""


END = r"""
</main>
<script>
const form = document.querySelector('form');
const query = document.getElementById('query');
const topic = document.getElementById('topic');
const state = document.getElementById('state');
const normalize = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const cards = Array.from(document.querySelectorAll('article'), node => ({
  node, text: normalize(node.textContent + ' ' + Array.from(node.querySelectorAll('footer a'),
    a => a.getAttribute('href')).join(' '))
}));
function filter() {
  const words = normalize(query.value).trim().split(/\s+/);
  let count = 0;
  for (const {node, text} of cards) {
    node.hidden = (topic.value !== '' && node.dataset.topic !== topic.value)
      || (state.value !== '' && node.dataset.state !== state.value)
      || !words.every(w => text.includes(w));
    if (!node.hidden) count++;
  }
  document.querySelector('output').textContent = 'Showing ' + count + ' of ' + cards.length;
  document.getElementById('empty').hidden = count !== 0;
}
function jump() {
  const target = document.getElementById(location.hash.slice(1));
  if (!target || target.tagName !== 'ARTICLE') return;
  if (target.hidden) {
    form.reset();
    filter();
  }
  target.scrollIntoView();
}
form.hidden = false;
form.addEventListener('input', filter);
form.addEventListener('submit', e => e.preventDefault());
form.addEventListener('reset', () => queueMicrotask(filter));
window.addEventListener('hashchange', jump);
filter();
jump();
</script>
</body></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if the saved page is outdated")
    args = parser.parse_args()
    page = ROOT / "index.html"
    html = build().encode("utf-8")
    if args.check:
        if not page.is_file() or page.read_bytes() != html:
            parser.error("Outdated catalog/index.html. Run python scripts/catalog_page.py")
        print("Catalog snapshot verified")
    else:
        page.write_bytes(html)
        print("Wrote catalog/index.html")


if __name__ == "__main__":
    main()
