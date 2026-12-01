#!/usr/bin/env python3
"""Reject editorial articles silently omitted from the public judicial library.

New Russian legal research pages must have a visible indexed card in the
library, not a hidden sitemap-only URL. Court directories, service pages and
the owner's diploma are deliberately not editorial articles.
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
        c.feed((ROOT / "sudebnaya-praktika-i-obraztsy.html").read_text("utf-8"))
        links = [path.lstrip("/") for path, _ in c.cards]
        self.assertEqual(len(links), len(set(links)), "Duplicated legal-article cards")
        self.assertEqual(len(c.cards), len(re.findall(r'class="legal-article"', (ROOT / "sudebnaya-praktika-i-obraztsy.html").read_text("utf-8"))))
        allowed = {"land", "housing", "family", "inheritance", "business", "other"}
        self.assertTrue(all(category in allowed for _, category in c.cards))
        self.assertFalse(set(links) - urls, "Library card missing from sitemap")
        self.assertTrue(all((ROOT / path).is_file() for path in links))
        required = []
        for path in sorted(urls):
            if "/" in path or not path.endswith(".html") or path.startswith(EXCLUDED_PREFIXES):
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
        print("EDITORIAL LIBRARY PASS:", len(links), "cards, all", len(required), "recent Article/NewsArticle pages included")


if __name__ == "__main__":
    unittest.main()
