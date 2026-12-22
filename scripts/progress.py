"""Regenerate the README milestones and the knot diagram from assets/progress.json."""
import argparse
from datetime import date
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- progress:start -->"
END = "<!-- progress:end -->"
STATES = {
    "done": ("Complete", "#80dac1"),
    "preparing": ("In preparation", "#ffbf71"),
    "planned": ("Planned", "#a9bfc5"),
}


def render(data):
    stamp = date.fromisoformat(data["updated"]).isoformat()
    stages = data["stages"]
    if not stages:
        raise ValueError("No milestones")
    width = 200 * len(stages)
    table = [f"**Updated {stamp}**", "", "| Milestone | Status | Evidence or next step |",
             "| --- | --- | --- |"]
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="216" viewBox="0 0 {width} 216">',
           f'<title>Research milestones · {stamp}</title>',
           '<rect width="100%" height="216" rx="16" fill="#142b30"/>',
           f'<path d="M36 42H{width-36}" fill="none" stroke="#c39962" stroke-width="8" stroke-linecap="round"/>',
           f'<path d="M36 42H{width-36}" stroke="#f6dbac" stroke-width="6" stroke-dasharray="3 5"/>']
    for index, stage in enumerate(stages, 1):
        title, status, link = stage["title"], stage["status"], stage["source"]
        label, color = STATES[status]
        if not (ROOT / link).is_file() or not stage["note"].strip():
            raise ValueError(f"Missing milestone evidence or plan for {title}")
        table.append(f"| [{index}. {title}]({link}) | {label} | {stage['note']} |")
        svg.append(f'<g transform="translate({200*index-100},0)" stroke="{color}" '
                   'stroke-linecap="round" stroke-linejoin="round" fill="none">')
        svg.append('<path d="M-6 53V42Q-6 30 0 30T6 42V51Q6 55 0 56V117" stroke-width="5"/>')
        if status == "done":
            svg.append('<path d="M0 64C-32 78 32 87 0 101C-32 87 32 78 0 64Z" stroke-width="7"/>')
        elif status == "preparing":
            svg.append('<path d="M0 68C-24 76 -11 99 6 92C21 86 15 73 4 75" stroke-width="6"/>')
        else:
            svg.append('<circle cy="83" r="13" stroke-dasharray="3 5" stroke-width="2.5"/>')
        svg.extend(['<path d="M0 112L-4 121M0 112L4 121" stroke-width="3"/>',
                    '<g font-family="DejaVu Sans, sans-serif" text-anchor="middle" stroke="none">',
                    f'<text y="155" fill="#ffffff" font-weight="bold" font-size="21">{escape(title)}</text>',
                    f'<text y="185" fill="{color}" font-size="17">{label}</text>', '</g></g>'])
    svg.append("</svg>")
    return "\n".join(table), "\n".join(svg) + "\n"


def update(text, block):
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        raise ValueError("Expected exactly one ordered pair of milestone markers")
    return text.split(START)[0] + START + "\n" + block + "\n" + END + text.split(END)[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    table, svg = render(json.loads((ROOT / "assets/progress.json").read_text(encoding="utf8")))
    readme = ROOT / "README.md"
    outputs = {readme: update(readme.read_text(encoding="utf8"), table), ROOT / "assets/progress.svg": svg}
    for path, content in outputs.items():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf8") != content:
                parser.error(f"Stale {path.name}. Run python scripts/progress.py")
        else:
            path.write_text(content, encoding="utf8", newline="\n")
    print("Progress verified" if args.check else "Updated README.md and assets/progress.svg")


if __name__ == "__main__":
    main()
