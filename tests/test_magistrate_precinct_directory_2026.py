from pathlib import Path
import json
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "data/magistrate-precincts-moscow-mo-2026.json").read_text(encoding="utf-8"))
HTML = (ROOT / "mirovye-sudi-moskvy-i-moskovskoy-oblasti.html").read_text(encoding="utf-8")
SITEMAP = (ROOT / "sitemap.xml").read_text(encoding="utf-8")

class MagistrateDirectoryTest(unittest.TestCase):
    def test_exact_official_inventory(self):
        rows = DATA["records"]
        self.assertEqual(len(rows), 845)
        self.assertEqual(len([x for x in rows if x["region"] == "Москва"]), 471)
        self.assertEqual(len([x for x in rows if x["region"] == "Московская область"]), 374)
        self.assertEqual(len({(x["region"], x["number"]) for x in rows}), len(rows))
        self.assertEqual(len(DATA["invalidRecords"]), 1)
        self.assertEqual(DATA["invalidRecords"][0]["number"], 155)
        self.assertTrue(DATA["invalidRecords"][0]["resolved"])
        self.assertTrue(any(x["number"] == 155 and x["region"] == "Московская область" and x["official"] == "https://155.mo.msudrf.ru/" for x in rows))

    def test_judicial_precincts_have_real_source_links(self):
        rows = DATA["records"]
        self.assertEqual(HTML.count('class="precinct"'), len(rows))
        for x in rows:
            with self.subTest(x=x["name"]):
                self.assertIn(x["official"], HTML)
                self.assertTrue(x["official"].startswith(("https://", "http://")))
                self.assertIn("msudrf.ru", x["official"]) if x["region"] == "Московская область" else self.assertIn("mos-sud.ru", x["official"])
        self.assertNotIn("http://http/155.mo.msudrf.ru", HTML)
        self.assertIn('href="/sudy-moskvy-i-moskovskoy-oblasti.html"', HTML)

    def test_unique_canonical_and_catalog_sitemap(self):
        url = "https://xn--80aafwvmkbibjcl2m.xn--p1ai/mirovye-sudi-moskvy-i-moskovskoy-oblasti.html"
        self.assertIn('<link rel="canonical" href="' + url + '"', HTML)
        urls = re.findall(r"<loc>(.*?)</loc>", SITEMAP)
        self.assertEqual(urls.count(url), 1)
        self.assertEqual(len(urls), len(set(urls)))

if __name__ == "__main__":
    unittest.main()
