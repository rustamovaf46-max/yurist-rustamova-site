from pathlib import Path
import json
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
C = json.loads((ROOT / "data/courts-moscow-mo-2026.json").read_text(encoding="utf-8"))["records"]
SITE = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
CAT = (ROOT / "sudy-moskvy-i-moskovskoy-oblasti.html").read_text(encoding="utf-8")
BASE = "https://xn--80aafwvmkbibjcl2m.xn--p1ai"

class CourtGuides2026Test(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(len(C), 98)
        self.assertEqual(len({x["slug"] for x in C}), len(C))
        self.assertEqual(len([x for x in C if x["region"] == "Москва" and x["category"] == "district"]), 35)
        self.assertEqual(len([x for x in C if x["region"] == "Московская область" and x["category"] == "district"]), 45)
    def test_every_court_has_unique_page_and_official_sources(self):
        titles = set()
        names = set()
        for x in C:
            with self.subTest(court=x["name"]):
                path = ROOT / x["slug"]
                self.assertTrue(path.is_file())
                s = path.read_text(encoding="utf-8")
                title = re.search(r"<title>(.*?)</title>", s, re.S)
                self.assertIsNotNone(title)
                self.assertNotIn(title.group(1), titles)
                titles.add(title.group(1))
                self.assertNotIn(x["name"], names)
                names.add(x["name"])
                self.assertIn(x["official"], s)
                self.assertIn(x["source"], s)
                self.assertIn('<link rel="canonical" href="' + BASE + '/' + x["slug"] + '"', s)
                self.assertIn('href="/sudy-moskvy-i-moskovskoy-oblasti.html"', s)
                self.assertIn("tel:+79099282398", s)
                self.assertIn(x["name"], s)
                self.assertIn("Официальный сайт", s)
                self.assertIn("не является", s)
    def test_sitemap_and_navigation(self):
        locs = re.findall(r"<loc>(.*?)</loc>", SITE)
        self.assertEqual(len(locs), len(set(locs)))
        for x in C:
            self.assertEqual(locs.count(BASE + '/' + x["slug"]), 1)
            self.assertIn('href="/' + x["slug"] + '"', CAT)
        self.assertEqual(locs.count(BASE + '/sudy-moskvy-i-moskovskoy-oblasti.html'), 1)
    def test_site_links_to_catalog(self):
        for path in ["index.html", "sudebnaya-praktika-i-obraztsy.html"]:
            self.assertIn('href="/sudy-moskvy-i-moskovskoy-oblasti.html"', (ROOT / path).read_text(encoding="utf-8"))

if __name__ == "__main__":
    unittest.main()
