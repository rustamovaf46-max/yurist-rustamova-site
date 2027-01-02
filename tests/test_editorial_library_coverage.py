#!/usr/bin/env python3
"""Reject editorial articles silently omitted from the public judicial library.

New Russian legal research pages must have a visible indexed card in the
library, not a hidden sitemap-only URL. Court directories, service pages and
the owner's diploma are deliberately not legal editorial articles. Technical
articles must stay reachable from their dedicated project showcase instead.
"""
import re
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
START = "2026-11-12"
EXCLUDED_PREFIXES = (
    "sud-msk-", "sud-mo-", "sudebnyy-yurist-",
    "diplom-", "o-yuriste-", "predstavitelstvo-",
)
TECHNICAL_SHOWCASES = {
    "zevs-avtonomnyy-ii-upravlyayushchiy-biznesom.html":
        "zevs-kak-sozdavali-yuridicheskiy-sayt.html",
}
CATALOGS = (
    "sudebnaya-praktika-i-obraztsy.html", "praktika-vs-i-ks.html",
)
ARTICLE_TYPE = re.compile(r'"@type"\s*:\s*"(?:Article|NewsArticle)"')
DATE_PUBLISHED = re.compile(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})"')


class Cards(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cards = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag != "a" or "legal-article" not in a.get("class", "").split():
            return
        self.cards.append((a.get("href", ""), a.get("data-category", "")))


class LibraryCoverage(unittest.TestCase):
    def test_every_new_editorial_article_is_in_library(self):
        sitemap = ET.parse(ROOT / "sitemap.xml")
        urls = {
            urlparse(n.text.strip()).path.lstrip("/")
            for n in sitemap.iter()
            if n.tag.endswith("loc") and n.text
        }
        c = Cards()
        for filename in CATALOGS:
            c.feed((ROOT / filename).read_text("utf-8"))
        links = [path.lstrip("/") for path, _ in c.cards]
        self.assertEqual(len(links), len(set(links)), "Duplicated legal-article cards")
        allowed = {"land", "housing", "family", "inheritance", "business", "other",
                   "procedure", "pension-social", "labor", "profession"}
        self.assertTrue(all(category in allowed for _, category in c.cards))
        self.assertFalse(set(links) - urls, "Library card missing from sitemap")
        self.assertTrue(all((ROOT / path).is_file() for path in links))
        required = []
        for path in sorted(urls):
            if "/" in path or not path.endswith(".html") or path.startswith(EXCLUDED_PREFIXES):
                continue
            if path in TECHNICAL_SHOWCASES:
                continue
            source_path = ROOT / path
            if not source_path.is_file():
                continue
            html = source_path.read_text("utf-8")
            publication = DATE_PUBLISHED.search(html)
            if publication and publication.group(1) >= START and ARTICLE_TYPE.search(html):
                required.append(path)
        self.assertTrue(required, "No recent Russian articles found")
        missing = sorted(set(required) - set(links))
        self.assertFalse(missing, "New legal articles absent from editorial library: " + ", ".join(missing))
        print("EDITORIAL LIBRARY PASS:", len(links), "cards, all", len(required), "recent legal Article/NewsArticle pages included")

    def test_garage_share_2027_01_02(self):
        slug = "pravo-sobstvennosti-garazh-paevoi-vznos-gsk-vs-2026.html"
        source = "https://vsrf.ru/lk/practice/stor_pdf/2585296#page=1"
        library = (ROOT / "sudebnaya-praktika-i-obraztsy.html").read_text("utf-8")
        self.assertEqual(library.count(f'href="/{slug}"'), 1)
        for prefix in ("", "en/", "zh/", "ar/"):
            with self.subTest(locale=prefix):
                text = (ROOT / (prefix + slug)).read_text("utf-8")
                practice = (ROOT / (prefix + "praktika-vs-i-ks.html")).read_text("utf-8")
                self.assertEqual(practice.count(f'href="/{prefix}{slug}"'), 1)
                self.assertIn(f'href="{source}"', text)
                self.assertIn("5-КГ26-106-К2", text)
                self.assertIn('"datePublished":"2027-01-02"', text)
                self.assertIn('"dateModified":"2027-01-02"', text)
                self.assertIn('src="/assets/garage-share-documents.svg"', text)
                self.assertIn('assets/garage-share-documents.png', text)
                self.assertNotIn("6-КГ26-4-К2", text)
        self.assertTrue((ROOT / "assets/garage-share-documents.svg").is_file())
        self.assertTrue((ROOT / "assets/garage-share-documents.png").is_file())

    def test_primary_library_filters_cover_every_card(self):
        html = (ROOT / "sudebnaya-praktika-i-obraztsy.html").read_text("utf-8")
        catalog = Cards()
        catalog.feed(html)
        filters = re.findall(r'<button\b[^>]*\bdata-filter="([^"]+)"', html)
        self.assertEqual(len(filters), len(set(filters)), "Duplicate filter")
        self.assertEqual(set(filters) - {"all"}, {category for _, category in catalog.cards})

    def test_technical_articles_are_in_the_project_showcase_not_legal_catalogs(self):
        catalogs = Cards()
        for filename in CATALOGS:
            catalogs.feed((ROOT / filename).read_text("utf-8"))
        legal_paths = {urlparse(link).path.lstrip("/") for link, _ in catalogs.cards}
        sitemap = ET.parse(ROOT / "sitemap.xml")
        sitemap_locations = {
            n.text.strip() for n in sitemap.iter() if n.tag.endswith("loc") and n.text
        }
        sitemap_by_path = {urlparse(url).path.lstrip("/"): url for url in sitemap_locations}
        canonical = re.compile(r'<link\b[^>]*\brel="canonical"[^>]*\bhref="([^"]+)"', re.I)
        project_section = re.compile(
            r'<section\b[^>]*\bid="tehnologii"[^>]*>(.*?)</section\s*>', re.I | re.S,
        )
        for article, project in TECHNICAL_SHOWCASES.items():
            for prefix in ("", "en/", "zh/", "ar/"):
                article_path = prefix + article
                project_path = prefix + project
                with self.subTest(article=article_path, project=project_path):
                    self.assertNotIn(article_path, legal_paths)
                    for path in (article_path, project_path):
                        self.assertIn(path, sitemap_by_path)
                        html = (ROOT / path).read_text("utf-8")
                        self.assertEqual(canonical.findall(html), [sitemap_by_path[path]])
                    story = (ROOT / project_path).read_text("utf-8")
                    sections = project_section.findall(story)
                    self.assertEqual(len(sections), 1)
                    self.assertIn(f'href="/{article_path}"', sections[0])


if __name__ == "__main__":
    unittest.main()
