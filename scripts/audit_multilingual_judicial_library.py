#!/usr/bin/env python3
"""Audit legal source links and translation coverage in the published file tree.

Uses repository HTML and sitemap only. It does NOT assert HTTP availability,
translation quality, successful REG.RU deployment or search-engine indexing.
"""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
LANGS = ("en", "zh", "ar")
LEGAL_DOMAINS = (
    "vsrf.ru", "ksrf.ru", "pravo.gov.ru", "consultant.ru",
    "minjust.gov.ru", "sfr.gov.ru", "epp.genproc.gov.ru",
    "government.ru", "ombudsmanbiz.ru", "fparf.ru",
)
ARTICLE_WITHOUT_ARTICLE_TAG = {
    "elektronnye-dokazatelstva-perepiska-v-sude-2026.html",
    "zaochnoe-reshenie-ne-polucheno-vosstanovlenie-sroka-vs-2026.html",
    "povtornaya-ekspertiza-stoimosti-zemelnogo-uchastka-vs-2026.html",
    "pereplata-zarplaty-schetnaya-oshibka-vs-2026.html",
    "snos-zdaniya-pravo-na-zemlyu-verhovnyy-sud-2026.html",
    "esv-seme-pogibshego-sotrudnika-mvd-sud-2026.html",
    "beregovaya-polosa-uchastok-dobrosovestnyy-pokupatel-vs-2026.html",
}
ANCHOR = re.compile(r'<a\b[^>]*\bhref=["\'](https?://[^"\']+)["\']', re.I)
CANONICAL = re.compile(r'<link\b[^>]*\brel=["\']canonical["\']', re.I)


def audit() -> dict:
    sitemap = ET.parse(ROOT / "sitemap.xml")
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    urls = [e.text.strip() for e in sitemap.findall(f".//{ns}loc") if e.text]
    duplicate_urls = sorted({u for u in urls if urls.count(u) > 1})
    by_path = {urlparse(u).path.lstrip("/"): u for u in urls}
    ru_paths = [
        p for p in by_path
        if p.endswith(".html") and not p.startswith(tuple(l + "/" for l in LANGS))
    ]
    missing_files, missing_legal_sources, locale_gaps, complete = [], [], [], []
    translated_source_gaps, canonical_gaps, language_gaps = [], [], []
    for path in ru_paths:
        local = ROOT / path
        if not local.is_file():
            missing_files.append(path)
            continue
        html = local.read_text(encoding="utf-8")
        is_article = "<article" in html or path in ARTICLE_WITHOUT_ARTICLE_TAG
        if is_article:
            external_urls = [u for u in ANCHOR.findall(html)]
            primary = []
            for u in external_urls:
                hostname = urlparse(u).hostname or ""
                if any(hostname == d or hostname.endswith("." + d) for d in LEGAL_DOMAINS):
                    primary.append(u)
            if not primary:
                missing_legal_sources.append(path)
        # A translation exists only when its actual file AND its sitemap loc exist.
        present = [l for l in LANGS if (ROOT / l / path).is_file()
                   and l + "/" + path in by_path]
        for lang in present:
            translated_path = lang + "/" + path
            translated_html = (ROOT / translated_path).read_text(encoding="utf-8")
            canonical = re.search(r'<link\\s+rel="canonical"\\s+href="([^"]+)"', translated_html, re.I)
            expected = by_path[translated_path]
            if canonical is None or canonical.group(1) != expected:
                canonical_gaps.append(translated_path)
            if f'<html lang="{lang}"' not in translated_html:
                language_gaps.append(translated_path)
            # Verify readable law/judicial references; don't count a MAX contact link.
            if is_article or "<article" in translated_html:
                legal_links = [
                    url for url in ANCHOR.findall(translated_html)
                    if any(
                        (urlparse(url).hostname or "") == d
                        or (urlparse(url).hostname or "").endswith("." + d)
                        for d in LEGAL_DOMAINS
                    )
                ]
                if not legal_links:
                    translated_source_gaps.append(translated_path)
        if len(present) == len(LANGS):
            complete.append(path)
        else:
            locale_gaps.append({"page": path, "missing": sorted(set(LANGS) - set(present))})
    report = {
        "sitemap_urls": len(urls),
        "unique_sitemap_urls": len(set(urls)),
        "russian_html_pages": len(ru_paths),
        "complete_ru_en_zh_ar_sets": len(complete),
        "missing_translation_sets": locale_gaps,
        "missing_legal_primary_source_links": missing_legal_sources,
        "translated_pages_missing_primary_links": translated_source_gaps,
        "translated_pages_with_canonical_mismatch": canonical_gaps,
        "translated_pages_with_language_mismatch": language_gaps,
        "missing_html_files": missing_files,
        "duplicate_sitemap_urls": duplicate_urls,
        "note": "GitHub files only; check deployment and legal accuracy independently",
    }
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict-sources", action="store_true",
                    help="Exit nonzero when legal articles lack outgoing primary-source links")
    ap.add_argument("--strict-translations", action="store_true",
                    help="Exit nonzero when Russian pages have fewer than three translations")
    ap.add_argument("--output", help="Optional JSON report path")
    args = ap.parse_args()
    result = audit()
    payload = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        dest = Path(args.output)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    if result["missing_html_files"] or result["duplicate_sitemap_urls"]:
        raise SystemExit(2)
    if args.strict_sources and (result["missing_legal_primary_source_links"] or result["translated_pages_missing_primary_links"]):
        raise SystemExit(3)
    if args.strict_translations and result["missing_translation_sets"]:
        raise SystemExit(4)
