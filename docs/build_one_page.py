"""Build ONE_PAGE.md, the whole documentation on a single page.

The folder pages (README.md and the files in docs/ and hardware/) stay the source. This script joins
them in reading order, turns the links between them into links inside the page, and fixes the paths of
figures and files so that they work from the repository root.

    python docs/build_one_page.py            # writes ONE_PAGE.md
    python docs/build_one_page.py --check    # exits with 1 if ONE_PAGE.md is out of date

The circuit catalogue (docs/circuits/README.md) is a long table of drawings and is linked, not copied.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "ONE_PAGE.md"

# (file, anchor, title in the table of contents)
PARTS = [
    ("README.md", "part-overview", "Overview and findings"),
    ("docs/how_it_works.md", "part-how-it-works", "How it works"),
    ("docs/worked_example.md", "part-worked-example", "Worked example, gate by gate"),
    ("docs/code_guide.md", "part-code-guide", "Guide to the code"),
    ("docs/experiments.md", "part-experiments", "Experiments and results"),
    ("hardware/README.md", "part-hardware", "IBM hardware study"),
    ("docs/faq.md", "part-faq", "Questions and answers"),
    ("results/README.md", "part-results", "Stored results"),
]
ANCHOR = {(ROOT / f).resolve(): a for f, a, _ in PARTS}

LINK = re.compile(r"(\]\()([^)\s]+)(\))")
SRC = re.compile(r'(src=")([^"]+)(")')
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")


def slug(text: str) -> str:
    """GitHub's anchor for a heading."""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[`*_]", "", text.lower())
    text = re.sub(r"[^\w\- ]", "", text)
    return text.strip().replace(" ", "-")


def headings(text: str) -> list[str]:
    out, fence = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        elif not fence:
            m = HEADING.match(line)
            if m:
                out.append(slug(m.group(2)))
    return out


def fragments() -> dict[Path, set[str]]:
    """The heading anchors of every part that appear once in the whole page."""
    seen: dict[str, int] = {}
    per: dict[Path, list[str]] = {}
    for f, _, _ in PARTS:
        hs = headings((ROOT / f).read_text())
        per[(ROOT / f).resolve()] = hs
        for h in hs:
            seen[h] = seen.get(h, 0) + 1
    return {p: {h for h in hs if seen[h] == 1} for p, hs in per.items()}


def fix_target(target: str, src_dir: Path, unique: dict[Path, set[str]]) -> str:
    if re.match(r"^([a-z]+:|#|mailto:)", target):
        return target
    path, _, frag = target.partition("#")
    resolved = (src_dir / path).resolve() if path else None
    if resolved in ANCHOR:
        if frag and frag in unique.get(resolved, set()):
            return "#" + frag
        return "#" + ANCHOR[resolved]
    if resolved is None:
        return target
    try:
        rel = resolved.relative_to(ROOT).as_posix()
    except ValueError:
        return target
    if path.endswith("/") and not rel.endswith("/"):
        rel += "/"
    return rel + ("#" + frag if frag else "")


def convert(rel_path: str, anchor: str, unique: dict[Path, set[str]]) -> str:
    src = ROOT / rel_path
    src_dir = src.parent
    lines, fence, first = [], False, True
    for line in src.read_text().splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
            lines.append(line)
            continue
        if fence:
            lines.append(line)
            continue
        m = HEADING.match(line)
        if m:
            level = min(len(m.group(1)) + 1, 6)
            line = "#" * level + " " + m.group(2)
            if first:
                line = f'<a id="{anchor}"></a>\n\n' + line
                first = False
        line = LINK.sub(lambda k: k.group(1) + fix_target(k.group(2), src_dir, unique) + k.group(3), line)
        line = SRC.sub(lambda k: k.group(1) + fix_target(k.group(2), src_dir, unique) + k.group(3), line)
        lines.append(line)
    return "\n".join(lines).rstrip() + "\n"


def build() -> str:
    unique = fragments()
    head = [
        "# MPPI with a quantum sampler: everything on one page",
        "",
        "**View:** [Folder pages](README.md) | **Everything on one page**",
        "",
        "This page joins the overview, the explanations, the experiments, the hardware study and the "
        "questions and answers in reading order. The folder pages are the source, and this file is "
        "generated from them by `python docs/build_one_page.py`. The drawings of every circuit are in the "
        "[circuit catalogue](docs/circuits/README.md).",
        "",
        "## Contents",
        "",
    ]
    head += [f"{i}. [{t}](#{a})" for i, (_, a, t) in enumerate(PARTS, 1)]
    head.append("")
    body = []
    for f, a, _ in PARTS:
        text = convert(f, a, unique)
        # the view switch of a folder page is dropped, this page has its own
        text = re.sub(r"^\*\*View:\*\*[^\n]*\n\n?", "", text, flags=re.M)
        body.append(text)
    return "\n".join(head) + "\n---\n\n" + "\n---\n\n".join(body)


def main() -> int:
    text = build()
    if "--check" in sys.argv:
        current = OUT.read_text() if OUT.exists() else ""
        if current != text:
            print("ONE_PAGE.md is out of date. Run: python docs/build_one_page.py")
            return 1
        print("ONE_PAGE.md is up to date")
        return 0
    OUT.write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(text.splitlines())} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
