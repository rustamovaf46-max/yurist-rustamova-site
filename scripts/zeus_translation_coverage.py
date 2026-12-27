#!/usr/bin/env python3
"""Audit multilingual coverage of the actual Russian legal library.

Runs without external dependencies. Screening for missing/shortened pages does
not certify translation accuracy; an editor must check legal meaning too.
"""
import importlib.util
from collections import Counter, defaultdict
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
import json
import re
import sys
from html import unescape
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
OUTPUT = BASE / "reports" / "zeus-translation-coverage-current.json"
LANGUAGES = ("en", "zh", "ar")
# Chinese source/target text has very different average char counts.
MIN_RATIO = {"en": 0.60, "zh": 0.30, "ar": 0.52}
LINK_RE = re.compile(r'<a\b(?=[^>]*class="legal-article")(?=[^>]*href="/([^"]+\.html)")', re.I)
ARTICLE_RE = re.compile(r'<article\b[^>]*>(.*?)</article>', re.I | re.S)
MAIN_RE = re.compile(r'<main\b[^>]*>(.*?)</main>', re.I | re.S)
ELEMENT_RE = re.compile(r'<(?:script|style)\b[^>]*>.*?</(?:script|style)>', re.I | re.S)
TAG_RE = re.compile(r"<[^>]+>")
JSON_LD_RE = re.compile(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})"')
MODIFIED_RE = re.compile(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})"')


def main_text(path):
    if not path.exists():
        return "", None, None, False
    html = path.read_text(encoding="utf-8", errors="replace")
    match = ARTICLE_RE.search(html) or MAIN_RE.search(html)
    text = match.group(1) if match else ""
    text = re.sub(r'<section class="source-references">.*?</section>', "", text, flags=re.I | re.S)
    text = ELEMENT_RE.sub(" ", text)
    text = re.sub(r"\s+", " ", TAG_RE.sub(" ", unescape(text))).strip()
    publish = JSON_LD_RE.search(html)
    modified = MODIFIED_RE.search(html)
    return text, publish.group(1) if publish else None, modified.group(1) if modified else None, True


def main():
    spec = importlib.util.spec_from_file_location("thematic_categories", BASE / "scripts/audit-thematic-images.py")
    classifier = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(classifier)
    families = defaultdict(dict)
    for entry in ET.parse(BASE / "sitemap.xml").getroot().findall(".//{*}url/{*}loc"):
        rel = urlsplit(entry.text).path.lstrip("/")
        if not rel or rel.endswith("/"):
            rel += "index.html"
        parts = rel.split("/")
        lang = parts[0] if parts[0] in LANGUAGES else "ru"
        slug = parts[-1]
        path = BASE / rel
        if not path.is_file():
            raise SystemExit(f"Sitemap file missing: {rel}")
        families[slug][lang] = classifier.categories(path.read_text(encoding="utf-8"), slug)
    categories = Counter()
    missing_expected_locales = []
    for slug, versions in sorted(families.items()):
        category = versions.get("ru", "no-russian-source")
        categories[category] += 1
        if category in {"editorial", "service"} or any(lang in versions for lang in LANGUAGES):
            absent = sorted({"ru", *LANGUAGES} - versions.keys())
            if absent:
                missing_expected_locales.append({"original": slug, "category": category, "missing": absent})
    slugs = [slug for slug, versions in sorted(families.items()) if versions.get("ru") == "editorial"]
    if not slugs:
        raise SystemExit("No Russian editorial families found in sitemap")
    debt = []
    overview = []
    for slug in slugs:
        ru_text, published, modified, exists = main_text(BASE / slug)
        if not exists or len(ru_text) < 500:
            raise SystemExit(f"Missing or invalid Russian source: {slug}")
        missing_or_short = {}
        lang_details = {}
        for lang in LANGUAGES:
            translation, pub, mod, found = main_text(BASE / lang / slug)
            ratio = round(len(translation) / len(ru_text), 3)
            suspected = not found or ratio < MIN_RATIO[lang]
            lang_details[lang] = {
                "exists": found, "text_characters": len(translation),
                "length_ratio_vs_ru": ratio, "suspected_incomplete": suspected,
                "published": pub, "modified": mod
            }
            if suspected:
                missing_or_short[lang] = {
                    "exists": found, "length_ratio": ratio,
                    "text_characters": len(translation)
                }
        item = {
            "original": slug, "ru_text_characters": len(ru_text),
            "published": published, "modified": modified,
            "translations": lang_details
        }
        overview.append(item)
        if missing_or_short:
            debt.append({"original": slug, "suspect_languages": missing_or_short})
    report = {
        "note": "Screening by length only, not human-certified translation fidelity. Do not mark debt cleared solely because ratio passes.",
        "minimum_length_ratios": MIN_RATIO,
        "all_family_counts_by_category": dict(sorted(categories.items())),
        "multilingual_families": sum(len(versions) == 4 for versions in families.values()),
        "missing_expected_locales": missing_expected_locales,
        "russian_originals": len(slugs),
        "pages_expected": len(slugs) * 4,
        "language_sets_suspected_incomplete": len(debt),
        "individual_translations_suspected_incomplete": sum(len(d["suspect_languages"]) for d in debt),
        "debt": debt, "page_details": overview,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f'ZEUS_COVERAGE originals={len(slugs)} pages={len(slugs)*4} suspect_sets={len(debt)} suspect_languages={report["individual_translations_suspected_incomplete"]}')
    print(f'ZEUS_COVERAGE_REPORT={OUTPUT.relative_to(BASE)}')
    return 2 if missing_expected_locales else 0


if __name__ == "__main__":
    sys.exit(main())
