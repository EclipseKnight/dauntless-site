#!/usr/bin/env python3
"""Regenerate the shared header and footer on every page from dev/shell/.

Usage:
  python3 dev/site-shell.py          # rewrite pages ({{root}} becomes ../ per depth)
  python3 dev/site-shell.py --check  # report pages that are stale

Markers in each page:
  <!-- shell:header:start --> ... <!-- shell:header:end -->
  <!-- shell:footer:start --> ... <!-- shell:footer:end -->
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHELL = ROOT / "dev" / "shell"
NAV = (SHELL / "nav.html").read_text().rstrip()
FOOTER = (SHELL / "footer.html").read_text().rstrip()
PAGES = json.loads((SHELL / "pages.json").read_text())

HEADER_RE = re.compile(r"(<!-- shell:header:start -->).*?(<!-- shell:header:end -->)", re.S)
FOOTER_RE = re.compile(r"(<!-- shell:footer:start -->).*?(<!-- shell:footer:end -->)", re.S)


def page_files() -> list[Path]:
    return sorted(p for p in ROOT.rglob("*.html") if "dev" not in p.parts)


def build(path: Path) -> tuple[str, bool]:
    html = path.read_text()
    if not HEADER_RE.search(html) or not FOOTER_RE.search(html):
        return html, False
    rel = path.relative_to(ROOT).as_posix()
    key = PAGES.get(rel, {}).get("nav", "")
    depth = len(rel.split("/")) - 1
    prefix = "../" * depth
    nav = NAV.replace("{{root}}", prefix)
    footer = FOOTER.replace("{{root}}", prefix)
    if key:
        nav = nav.replace(f'data-nav="{key}"', f'data-nav="{key}" aria-current="page"')
    html = HEADER_RE.sub(lambda m: m.group(1) + "\n" + nav + "\n" + m.group(2), html)
    html = FOOTER_RE.sub(lambda m: m.group(1) + "\n" + footer + "\n" + m.group(2), html)
    return html, True


def main() -> int:
    check = "--check" in sys.argv
    stale: list[str] = []
    missing_markers: list[str] = []
    for path in page_files():
        built, ok = build(path)
        rel = path.relative_to(ROOT).as_posix()
        if not ok:
            missing_markers.append(rel)
            continue
        if built != path.read_text():
            if check:
                stale.append(rel)
            else:
                path.write_text(built)
    if missing_markers:
        print("missing shell markers: " + ", ".join(missing_markers))
    if check:
        if stale:
            print("stale pages: " + ", ".join(stale))
            return 1
        print(f"site shell OK ({len(page_files())} pages)")
        return 0
    print(f"updated {len(page_files()) - len(missing_markers)} pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
