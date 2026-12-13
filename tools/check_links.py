#!/usr/bin/env python3
"""Check that every relative markdown link and anchor in README.md and
submission/*.md resolves to an existing file (and heading anchor).

External http(s) links are listed as INFO, not fetched (no network guarantee).
Exit 1 if any relative link dangles. Run: python tools/check_links.py
"""
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def slug(title):
    s = title.strip().lower()
    s = re.sub(r"[^\w\s-]", "", s)
    return re.sub(r"\s+", "-", s)


def anchors(path):
    out = set()
    try:
        text = path.read_text(errors="ignore")
    except OSError:
        return out
    for line in text.splitlines():
        m = re.match(r"#{1,6}\s+(.*)", line)
        if m:
            out.add(slug(m.group(1)))
    return out


def main():
    targets = [ROOT / "README.md"] + sorted((ROOT / "submission").glob("*.md"))
    problems = []
    checked = 0
    for md in targets:
        base = md.parent
        for url in LINK_RE.findall(md.read_text(errors="ignore")):
            url = url.strip()
            if not url or url.startswith("#"):
                if url.startswith("#") and len(url) > 1:
                    checked += 1
                    if url[1:] not in anchors(md):
                        problems.append(f"{md.relative_to(ROOT)}: missing anchor {url}")
                continue
            parsed = urlparse(url)
            if parsed.scheme in ("http", "https", "mailto"):
                continue
            checked += 1
            path_part = unquote(parsed.path)
            dest = (base / path_part).resolve() if path_part else md
            rel = dest.relative_to(ROOT) if str(dest).startswith(str(ROOT)) else dest
            if not dest.exists():
                problems.append(f"{md.relative_to(ROOT)}: dangling link -> {url}")
            elif parsed.fragment and dest.suffix == ".md":
                if parsed.fragment not in anchors(dest):
                    problems.append(f"{rel}: missing anchor #{parsed.fragment} (from {url})")
    print(f"checked {checked} relative links/anchors in {len(targets)} files")
    if problems:
        print("FAIL:")
        for p in problems:
            print(f"  {p}")
        return 1
    print("PASS: all relative links resolve")
    return 0


if __name__ == "__main__":
    sys.exit(main())
