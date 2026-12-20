#!/usr/bin/env python3
"""Static checks for the site. Run before every push.

  python3 dev/check-site.py

Checks:
- shell blocks match dev/shell (delegates to site-shell.py --check)
- every page is listed in dev/shell/pages.json and every listed page exists
- local href/src targets exist
- exactly one nav link has aria-current on pages with a nav entry, none otherwise
- element ids are unique per page
- the changelog has dated entries with <time class="cl-when">
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = json.loads((ROOT / "dev" / "shell" / "pages.json").read_text())
HTML = sorted(p for p in ROOT.rglob("*.html") if "dev" not in p.parts)
HREF_RE = re.compile(r'(?:href|src)="([^"]+)"')
ID_RE = re.compile(r'\sid="([^"]+)"')

errors: list[str] = []

shell = subprocess.run([sys.executable, str(ROOT / "dev" / "site-shell.py"), "--check"], capture_output=True, text=True)
if shell.returncode != 0:
    errors.append((shell.stdout or shell.stderr).strip())

for path in HTML:
    rel = path.relative_to(ROOT).as_posix()
    if rel not in PAGES:
        errors.append(f"{rel}: not listed in dev/shell/pages.json")
for rel in PAGES:
    if not (ROOT / rel).exists():
        errors.append(f"{rel}: listed in pages.json but missing")

for path in HTML:
    rel = path.relative_to(ROOT).as_posix()
    html = path.read_text()

    for href in HREF_RE.findall(html):
        if href.startswith(("http://", "https://", "mailto:", "data:")):
            continue
        frag = href.split("#", 1)[1] if "#" in href else ""
        if href.startswith("#"):
            if frag and not re.search(r'\bid="' + re.escape(frag) + r'"', html):
                errors.append(f"{rel}: broken fragment {href}")
            continue
        target = href.split("#")[0].split("?")[0]
        if not target:
            continue
        if target.startswith("/"):
            f = ROOT / target.lstrip("/")
        else:
            f = path.parent / target
        if target.endswith("/") or f.is_dir():
            f = f / "index.html"
        if not f.exists():
            errors.append(f"{rel}: missing target {href}")
        elif frag and f.suffix == ".html" and not re.search(r'\bid="' + re.escape(frag) + r'"', f.read_text()):
            errors.append(f"{rel}: broken fragment {href}")

    header_match = re.search(r'<header class="site-nav">.*?</header>', html, re.S)
    current = header_match.group(0).count('aria-current="page"') if header_match else 0
    expected = 1 if PAGES.get(rel, {}).get("nav") else 0
    if current != expected:
        errors.append(f"{rel}: aria-current count {current}, expected {expected}")

    ids = ID_RE.findall(html)
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        errors.append(f"{rel}: duplicate ids {sorted(dupes)}")

cl = (ROOT / "changelog.html").read_text()
if cl.count('class="cl-day"') < 1:
    errors.append("changelog.html: no cl-day entries")
if 'time class="cl-when"' not in cl:
    errors.append("changelog.html: no time.cl-when stamps")

if errors:
    print("\n".join(errors))
    print(f"FAILED ({len(errors)} problems)")
    raise SystemExit(1)

print(f"site shell OK ({len(HTML)} pages)")
print("site checks OK")
