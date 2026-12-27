"""Regression: real navigation hubs at the three previously missing roots."""
import json,re,unittest,xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin,urlparse

ROOT=Path(__file__).resolve().parents[1]
BASE="https://xn--80aafwvmkbibjcl2m.xn--p1ai"
LANGS=("en","zh","ar")

class Page(HTMLParser):
    def __init__(self,text):
        super().__init__();self.links=[];self.lang=None;self.canon=[];self.h1=0;self.feed(text)
    def handle_starttag(self,t,a):
        a=dict(a)
        if t=="a" and a.get("href"):self.links.append(a["href"])
        if t=="html":self.lang=a.get("lang")
        if t=="link" and a.get("rel")=="canonical":self.canon.append(a.get("href"))
        if t=="h1":self.h1+=1

class LanguageHubs(unittest.TestCase):
    def test_slash_urls_are_hubs_with_existing_destinations(self):
        tree=ET.parse(ROOT/"sitemap.xml")
        urls={x.text for x in tree.findall(".//{*}loc")}
        for lang in LANGS:
            with self.subTest(lang=lang):
                url=BASE+"/"+lang+"/"
                self.assertIn(url, urls)
                self.assertNotIn(url+"index.html", urls)
                source=(ROOT/lang/"index.html").read_text()
                page=Page(source)
                self.assertEqual(page.canon,[url]);self.assertEqual(page.lang,lang);self.assertEqual(page.h1,1)
                self.assertIn('content="index,follow"',source)
                self.assertNotIn('http-equiv="refresh"',source.lower())
                schema=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',source,re.S)[1])
                self.assertEqual(schema["@type"],"CollectionPage");self.assertEqual(schema["url"],url)
                internal={urljoin(url,h) for h in page.links if urlparse(urljoin(url,h)).netloc==urlparse(BASE).netloc}
                listed={h for h in internal if h.startswith(url) and h.endswith(".html")}
                self.assertGreaterEqual(len(listed),20)
                expected={BASE+"/"+lang+"/"+f.name for f in (ROOT/lang).glob("*.html") if f.name!="index.html"}
                self.assertEqual(listed,expected,"Hub must reach every translated source file")
                disclosures={url+'privacy-policy.html',url+'analytics-consent.html'}
                self.assertTrue(disclosures<=listed)
                self.assertTrue((listed-disclosures)<=urls)
                self.assertTrue(disclosures.isdisjoint(urls))
                for disclosure in disclosures:
                    self.assertIn('name="robots" content="noindex,follow"', (ROOT/urlparse(disclosure).path.lstrip('/')).read_text())
                for target in listed:
                    self.assertTrue((ROOT/urlparse(target).path.lstrip("/")).is_file(),target)
                self.assertIn("tel:+79099282398",page.links)
                self.assertIn("/privacy-policy.html",page.links)
    def test_film_publication_link_persists_in_each_language(self):
        slug="edinstvo-rossiyskoy-zashchity-video.html"
        ok="https://ok.ru/profile/598086986004/statuses/159024880880916"
        urls={x.text for x in ET.parse(ROOT/"sitemap.xml").findall(".//{*}loc")}
        for lang in ("",)+LANGS:
            with self.subTest(lang=lang or "ru"):
                rel=f"{lang}/{slug}" if lang else slug
                text=(ROOT/rel).read_text()
                self.assertIn(BASE+"/"+rel,urls)
                links=re.findall(r'<a[^>]*href="'+re.escape(ok)+r'"[^>]*>',text)
                self.assertEqual(len(links),1)
                self.assertIn('rel="noopener noreferrer"',links[0])
                self.assertIn('<source src="/assets/edinstvo-rossiyskoy-zashchity.mp4"',text)

    def test_film_video_upload_datetime_matches_original_source(self):
        # Original YouTube metadata: https://www.youtube.com/watch?v=4RFgpjK-zIo
        from datetime import datetime
        import json
        expected = "2026-12-22T16:25:12-08:00"
        for lang in ("",)+LANGS:
            rel = (lang+"/" if lang else "")+"edinstvo-rossiyskoy-zashchity-video.html"
            text=(ROOT/rel).read_text()
            docs=[json.loads(raw) for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>',text,re.S)]
            def videos(obj):
                if isinstance(obj,dict):
                    if obj.get("@type")=="VideoObject": yield obj
                    for val in obj.values(): yield from videos(val)
                elif isinstance(obj,list):
                    for val in obj: yield from videos(val)
            found=[v for doc in docs for v in videos(doc)]
            self.assertEqual(len(found),1,rel)
            self.assertEqual(found[0]["uploadDate"],expected,rel)
            self.assertIsNotNone(datetime.fromisoformat(found[0]["uploadDate"]).tzinfo)
            self.assertIn("4RFgpjK-zIo",found[0]["embedUrl"])

    def test_russian_home_links_to_all_hubs(self):
        text=(ROOT/"index.html").read_text()
        for lang in LANGS:
            self.assertIn(f'href="/{lang}/"',text)
    def test_robots_allow_language_roots(self):
        text=(ROOT/"robots.txt").read_text()
        self.assertIn("Allow: /",text)
        for lang in LANGS:self.assertNotIn("Disallow: /"+lang+"/",text)

if __name__=="__main__":unittest.main()
