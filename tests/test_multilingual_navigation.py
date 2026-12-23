"""Translation URLs must be navigable, not only discoverable in sitemap/hreflang."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import unittest
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = {'en', 'zh', 'ar'}


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.hrefs = set()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if values.get('id'):
            self.ids.add(values['id'])
        if tag == 'a' and values.get('href'):
            self.hrefs.add(values['href'])


class MultilingualNavigation(unittest.TestCase):
    def test_public_translation_links_and_in_page_anchors(self):
        urls = [n.text for n in ET.parse(ROOT / 'sitemap.xml').iter()
                if n.tag.endswith('}loc') and n.text]
        pages = {}
        for url in urls:
            path = unquote(urlsplit(url).path) or '/'
            page = Links()
            relative = path.lstrip('/') or 'index.html'
            if relative in {'en/', 'zh/', 'ar/'}:
                relative += 'index.html'
            page.feed((ROOT / relative).read_text(encoding='utf-8'))
            pages[url] = page
        incoming = Counter()
        missing_anchors = []
        for url, page in pages.items():
            origin = urlsplit(url)
            for href in page.hrefs:
                target = urlsplit(urljoin(url, href))
                if (target.scheme, target.netloc) != (origin.scheme, origin.netloc):
                    continue
                dest = f'{target.scheme}://{target.netloc}{target.path}'
                if dest != url and dest in pages:
                    incoming[dest] += 1
                if target.fragment and dest in pages and unquote(target.fragment) not in pages[dest].ids:
                    missing_anchors.append((url, href))
        translations = {url for url in urls if urlsplit(url).path.split('/')[1] in LANGUAGES}
        self.assertTrue(translations)
        self.assertEqual([], sorted(translations - set(incoming)), 'Sitemap-only translations')
        self.assertEqual([], sorted(set(missing_anchors)), 'Dead in-page navigation links')


if __name__ == '__main__':
    unittest.main()
