#!/usr/bin/env python3
"""Checks that every public page can be found and previews correctly.

Run from the repo root:
    python3 .github/scripts/site_check.py           check only, exit 1 on any problem
    python3 .github/scripts/site_check.py --write   rebuild sitemap.xml first, then check

A page is any .html file in the repo root, except search-engine verification files.
"""
import glob, os, re, subprocess, sys

BASE = "https://thinkinglabs.academy/"
SKIP_PREFIXES = ("google",)
ORDER = ["index.html", "schools.html", "research.html", "thinking-buddy.html", "private.html"]


def pages():
    found = [f for f in sorted(glob.glob("*.html")) if not f.startswith(SKIP_PREFIXES)]
    return [f for f in ORDER if f in found] + [f for f in found if f not in ORDER]


def url(page):
    return BASE if page == "index.html" else BASE + page


def last_changed(page):
    out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", page],
                         capture_output=True, text=True).stdout.strip()
    return out or None


def write_sitemap():
    rows = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for p in pages():
        rows += ["  <url>", f"    <loc>{url(p)}</loc>"]
        d = last_changed(p)
        if d:
            rows.append(f"    <lastmod>{d}</lastmod>")
        rows.append("  </url>")
    rows.append("</urlset>")
    with open("sitemap.xml", "w", encoding="utf-8") as fh:
        fh.write("\n".join(rows) + "\n")


def check():
    problems = []
    sitemap = open("sitemap.xml", encoding="utf-8").read() if os.path.exists("sitemap.xml") else ""
    listed = set(re.findall(r"<loc>(.*?)</loc>", sitemap))
    if not os.path.exists("robots.txt"):
        problems.append("robots.txt is missing")
    for p in pages():
        t = open(p, encoding="utf-8").read()
        if url(p) not in listed:
            problems.append(f"{p}: not listed in sitemap.xml")
        for label, pattern in [("title", r"<title>\s*\S"),
                               ("description", r'<meta name="description"'),
                               ("canonical address", r'rel="canonical"'),
                               ("preview title (og:title)", r'property="og:title"'),
                               ("preview image (og:image)", r'property="og:image"')]:
            if not re.search(pattern, t):
                problems.append(f"{p}: missing {label}")
        for img in set(re.findall(r'content="' + re.escape(BASE) + r'([^"]+\.(?:png|jpe?g|webp))"', t)):
            if not os.path.exists(img):
                problems.append(f"{p}: preview image {img} is not in the repo")
    for loc in listed:
        name = loc[len(BASE):] or "index.html"
        if not os.path.exists(name):
            problems.append(f"sitemap.xml lists {loc} but that file is not in the repo")
    return problems


if __name__ == "__main__":
    if "--write" in sys.argv:
        write_sitemap()
    found = check()
    for line in found:
        print("PROBLEM:", line)
    print(f"{len(pages())} pages checked, {len(found)} problems")
    sys.exit(1 if found else 0)
