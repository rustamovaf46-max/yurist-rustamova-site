#!/usr/bin/env python3
"""ZEUS: deterministic SEO checks for all published static pages.

Read-only. Does not edit HTML, analytics, sitemap, or deployment.
Exit 1 for errors and publish Markdown to GitHub Actions step summary.
"""
from __future__ import annotations

import json
import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse, unquote
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://xn--80aafwvmkbibjcl2m.xn--p1ai/"
HOST = urlparse(SITE).hostname
EXCLUDED = {"googled3be2855f213bfb7.html",
            "yandex_f716343b29761cf2.html"}

# These six legal utility disclosures are reachable from the site but
# intentionally noindex and outside the editorial sitemap. No generic exception
# is made for other noindex pages.
UTILITY_NO_INDEX = {f"{lang}/{slug}.html" for lang in ("en","zh","ar")
                    for slug in ("analytics-consent","privacy-policy")}

ZEN_VERIFICATION_FILE = re.compile(r"zen_([A-Za-z0-9]{64})\.html")


def is_zen_verification_file(path, relative):
    """Exclude only root confirmation files containing their matching token."""
    match = ZEN_VERIFICATION_FILE.fullmatch(relative)
    if not match:
        return False
    expected = f'<meta name="zen-verification" content="{match[1]}" />'
    try:
        return path.read_text(encoding="utf-8").strip() == expected
    except (OSError, UnicodeError):
        return False  # Leave malformed/unreadable files under normal audit.


class Scan(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title_count = 0
        self.title_text = []
        self.in_title = False
        self.h1 = 0
        self.description = ""
        self.robots = ""
        self.canonicals = []
        self.links = []
        self.ids = set()
        self.images = []
        self.assets = []
        self.analytics_script = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag in ("img", "video", "audio", "source", "script"):
            for attr in ("src", "poster"):
                if a.get(attr):
                    self.assets.append(a[attr])
        if tag == "link" and a.get("href"):
            self.assets.append(a["href"])
        if tag == "title":
            self.in_title = True
            self.title_count += 1
        elif tag == "h1":
            self.h1 += 1
        elif tag == "meta":
            name = (a.get("name") or "").lower()
            if name == "description":
                self.description = a.get("content") or ""
            if name == "robots":
                self.robots = (a.get("content") or "").lower()
        elif tag == "link":
            if "canonical" in (a.get("rel") or "").lower().split():
                self.canonicals.append(a.get("href") or "")
        elif tag == "a":
            href = a.get("href")
            if href:
                self.links.append(href)

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title_text.append(data)

def local_name(url):
    """Normalize a same-host HTML URL to a safe site-relative filename."""
    p = urlparse(urljoin(SITE, url))
    if p.hostname != HOST or p.scheme not in ("http", "https"):
        return None
    path = unquote(p.path)
    if path in ("", "/"):
        return "index.html"
    if path in ("/en/", "/zh/", "/ar/"):
        return path.lstrip("/") + "index.html"
    if not path.endswith(".html"):
        return None
    relative = Path(path.lstrip("/"))
    if ".." in relative.parts or not relative.parts or relative.is_absolute():
        return None
    return relative.as_posix()

def main():
    errors = []
    warnings = []
    published = set()
    for path in ROOT.rglob("*.html"):
        relative = path.relative_to(ROOT)
        if (path.name in EXCLUDED or any(part.startswith(".") for part in relative.parts)
                or relative.parts[0] in {"tests", "_site", "node_modules", "seo-drafts"}):
            continue
        name = relative.as_posix()
        if not is_zen_verification_file(path, name):
            published.add(name)
    # Sitemap membership is checked independently below: verification URLs
    # are not editorial pages and must not appear in sitemap.xml.
    try:
        doc = ElementTree.parse(ROOT / "sitemap.xml")
        sitemap = []
        missing_dates = 0
        for url in doc.findall(".//{*}url"):
            loc = url.findtext("{*}loc", "")
            sitemap.append(loc)
            lastmods = url.findall("{*}lastmod")
            if not lastmods:
                missing_dates += 1
            elif len(lastmods) > 1:
                errors.append("Duplicate sitemap lastmod: " + loc)
    except (ElementTree.ParseError, OSError) as e:
        print("Sitemap unreadable:", e, file=sys.stderr)
        return 1
    from_sitemap = [local_name(loc) for loc in sitemap]
    for loc, name in zip(sitemap, from_sitemap):
        if name is None or name not in published:
            errors.append("Sitemap points outside published HTML: " + loc)
        elif name in UTILITY_NO_INDEX:
            errors.append("Noindex legal utility page must not be in sitemap: " + name)
    for name in sorted(UTILITY_NO_INDEX - published):
        errors.append("Missing localized legal utility page: " + name)
    for name in sorted(published - UTILITY_NO_INDEX - set(from_sitemap)):
        errors.append("Published page missing from sitemap: " + name)
    if len(sitemap) != len(set(sitemap)):
        errors.append("Duplicate sitemap URLs")
    if missing_dates:
        warnings.append(str(missing_dates) + " sitemap URLs lack lastmod (do not fabricate modification dates)")
    robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
    if "Sitemap: " + SITE + "sitemap.xml" not in robots:
        errors.append("robots.txt lacks canonical sitemap URL")
    if "Disallow: /" in robots:
        errors.append("robots.txt blocks all pages")
    scans = {}
    for name in sorted(published):
        page = ROOT / name
        try:
            html = page.read_text(encoding="utf-8")
            p = Scan()
            p.feed(html)
        except (OSError, UnicodeError) as e:
            errors.append(name + ": cannot read HTML: " + str(e))
            continue
        scans[name] = p
        public_path = "" if name == "index.html" else name
        if name in {"en/index.html", "zh/index.html", "ar/index.html"}:
            public_path = name.removesuffix("index.html")
        expected = urljoin(SITE, public_path)
        if p.title_count != 1 or not "".join(p.title_text).strip():
            errors.append(name + ": missing/duplicate title")
        if p.h1 != 1:
            errors.append(name + ": expected one H1; found " + str(p.h1))
        if name in UTILITY_NO_INDEX:
            if set(re.split(r"[,\s]+",p.robots)) != {"noindex","follow"}:
                errors.append(name + ": legal utility page must be noindex,follow")
            if p.canonicals:
                errors.append(name + ": legal utility page must not declare canonical")
        else:
            if not p.description.strip():
                warnings.append(name + ": missing meta description")
            if "noindex" in p.robots:
                errors.append(name + ": noindex detected")
            if p.canonicals != [expected]:
                errors.append(name + ": non-self canonical: " + repr(p.canonicals))
        if len(html) < 2500:
            warnings.append(name + ": unusually small HTML; inspect substantive content")
        for href in p.links:
            target = local_name(urljoin(expected, href))
            if target and target.endswith(".html") and target not in published and target not in EXCLUDED:
                errors.append(name + ": broken internal HTML link to " + target)
    # Verify anchors against the destination file, not only link filenames.
    # A static link to a nonexistent #fragment renders a clickable but broken
    # service button; a valid target must exist in the HTML at build time.
    for name, page in sorted(scans.items()):
        public_path = "" if name == "index.html" else name
        if name in {"en/index.html", "zh/index.html", "ar/index.html"}:
            public_path = name.removesuffix("index.html")
        here = urljoin(SITE, public_path)
        for href in page.links:
            parsed = urlparse(urljoin(here, href))
            if parsed.hostname != HOST or not parsed.fragment:
                continue
            target = local_name(parsed.geturl())
            if not target or target not in scans:
                continue
            fragment = unquote(parsed.fragment)
            if fragment not in scans[target].ids:
                warnings.append(name + ": broken internal section anchor " + href + " (missing #" + fragment + " in " + target + ")")
        for asset in page.assets:
            parsed = urlparse(urljoin(here, asset))
            if parsed.hostname != HOST:
                continue
            if parsed.path.startswith("/assets/"):
                asset_path = ROOT / unquote(parsed.path).lstrip("/")
                if not asset_path.is_file():
                    errors.append(name + ": missing local asset " + asset)

    if "sudebnaya-praktika-i-obraztsy.html" in scans:
        library = scans["sudebnaya-praktika-i-obraztsy.html"]
        listed = {local_name(h) for h in library.links}
        for name in sorted(published - {"index.html", "privacy-policy.html",
                                        "sudebnaya-praktika-i-obraztsy.html",
                                        "zemelnye-spory-yurist-moskva.html", "semeynye-spory-yurist-moskva.html",
                                        "nasledstvennye-spory-yurist-moskva.html",
                                        "zhilishchnye-spory-yurist-moskva.html",
                                        "arbitrazhnye-spory-yurist-moskva.html",
                                        "pensionnye-spory-sfr-sud-moskva.html",
                                        "voennye-spory-vyplaty-semyam-moskva.html",
                                        "sudebnyy-yurist-goroda-moskovskoy-oblasti.html",
                                        "sudebnyy-yurist-moskva-stantsii-metro.html"}):
            if "/" in name:
                continue  # Language variants belong in hreflang/navigation, not the Russian article catalog.
            if name not in listed:
                warnings.append(name + ": no direct link from articles library")
    report = [
        "# ZEUS — технический SEO-аудит",
        "",
        "- Публичных HTML: **" + str(len(published)) + "**",
        "- Индексируемых HTML: **" + str(len(published-UTILITY_NO_INDEX)) + "**; служебных noindex: **" + str(len(published & UTILITY_NO_INDEX)) + "**",
        "- URL в sitemap.xml: **" + str(len(sitemap)) + "**",
        "- Ошибок: **" + str(len(errors)) + "**",
        "- Предупреждений: **" + str(len(warnings)) + "**",
        "",
        "Проверка исходников **не** подтверждает HTTP 200, реальную публикацию на REG.RU, "
        "индексацию или позиции — для них нужны отдельные внешние проверки.",
    ]
    for label, items in [("Ошибки", errors), ("Предупреждения", warnings)]:
        if items:
            report += ["", "## " + label] + ["- " + item for item in items[:100]]
    output = "\n".join(report) + "\n"
    print(output)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(output)
    return 1 if errors else 0

if __name__ == "__main__":
    sys.exit(main())
