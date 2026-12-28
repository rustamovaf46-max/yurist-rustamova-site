"""Price landing page regression checks; source presence is not deployment proof."""
from pathlib import Path
from xml.etree import ElementTree as ET
import re
import json
import unittest

ROOT = Path(__file__).resolve().parents[1]
HOST = "https://xn--80aafwvmkbibjcl2m.xn--p1ai"
SLUG = "stoimost-sudebnogo-predstavitelstva-moskva.html"
LANGUAGES = ("ru", "en", "zh", "ar")


def href(lang):
    return HOST + "/" + ("" if lang == "ru" else lang + "/") + SLUG


class PricePages(unittest.TestCase):
    def test_exact_self_canonicals_and_reciprocal_translations(self):
        for lang in LANGUAGES:
            with self.subTest(lang=lang):
                p = ROOT / (SLUG if lang == "ru" else f"{lang}/{SLUG}")
                self.assertTrue(p.is_file(), f"Missing page: {p}")
                content = p.read_text(encoding="utf-8")
                self.assertIn(f'<html lang="{lang}"', content)
                self.assertIn(f'<link rel="canonical" href="{href(lang)}">', content)
                self.assertGreater(len(content), 5000)
                for other in LANGUAGES:
                    self.assertIn(f'hreflang="{other}" href="{href(other)}"', content)
                self.assertIn(f'hreflang="x-default" href="{href("ru")}"', content)
                self.assertIn("50000", content)  # Structured price minimum
                self.assertIn("tel:+79099282398", content)
                self.assertIn("max.ru/", content)
                self.assertNotIn("Сурикова, 20", content)
                if lang == "ar":
                    self.assertIn('dir="rtl"', content)

    def test_sitemap_has_all_four_urls_once(self):
        root = ET.fromstring((ROOT / "sitemap.xml").read_text(encoding="utf-8"))
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locs = [x.text for x in root.findall(".//s:loc", namespaces=ns)]
        self.assertEqual(len(locs), len(set(locs)))
        for lang in LANGUAGES:
            self.assertEqual(locs.count(href(lang)), 1)

    def test_ru_landing_intents_and_thematic_price_links(self):
        price = (ROOT / SLUG).read_text(encoding="utf-8")
        general = (ROOT / "predstavitelstvo-v-sude-moskva.html").read_text(encoding="utf-8")
        title = "Стоимость представительства в суде в Москве и МО — от 50 000 ₽"
        h1 = "Стоимость представительства в суде в Москве и Московской области"
        self.assertIn(f"<title>{title}</title>", price)
        self.assertIn(f'<meta property="og:title" content="{title}">', price)
        self.assertIn(f"<h1>{h1}</h1>", price)
        graph = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', price, re.S).group(1))["@graph"]
        self.assertEqual(next(x for x in graph if x["@type"] == "WebPage")["name"], title)
        service = next(x for x in graph if x["@type"] == "Service")
        self.assertEqual(service["name"], h1)
        self.assertEqual(service["offers"]["priceSpecification"]["minPrice"], 50000)
        self.assertIn("Сколько стоит представительство в суде по гражданскому делу?", price)
        self.assertIn("<title>Представительство в суде в Москве и МО — судебный юрист</title>", general)
        self.assertIn("<h1>Представительство в суде в Москве и Московской области</h1>", general)
        for page in ("zemelnye-spory-yurist-moskva.html", "semeynye-spory-yurist-moskva.html",
                     "zhilishchnye-spory-yurist-moskva.html", "pensionnye-spory-sfr-sud-moskva.html"):
            with self.subTest(page=page):
                content = (ROOT / page).read_text(encoding="utf-8")
                self.assertEqual(content.count(f'<a href="/{SLUG}">'), 1)

    def test_prominent_internal_links_to_pricing(self):
        for page in ("index.html", "predstavitelstvo-v-sude-moskva.html",
                     "kontakty.html", "sudebnaya-praktika-i-obraztsy.html"):
            with self.subTest(page=page):
                self.assertIn("/" + SLUG, (ROOT / page).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
