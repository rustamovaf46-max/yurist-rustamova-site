"""Independent source contracts for every canonical sitemap page."""
import importlib.util
import re
import unittest
from pathlib import Path
from urllib.parse import urlsplit
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('owner_identity', ROOT / 'scripts/install-owner-identity.py')
identity = importlib.util.module_from_spec(spec)
spec.loader.exec_module(identity)

class SignatureParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.depth = 0; self.links = []; self.signatures = 0; self.footer_depth = 0; self.in_footer = False; self.ids = set()
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a: self.ids.add(a['id'])
        if tag == 'footer': self.footer_depth += 1
        if tag == 'aside' and 'site-owner-signature' in a.get('class', '').split():
            self.depth += 1; self.signatures += 1; self.in_footer = self.footer_depth > 0
        if self.depth and tag == 'a': self.links.append(a.get('href'))
    def handle_endtag(self, tag):
        if tag == 'aside' and self.depth: self.depth -= 1
        if tag == 'footer': self.footer_depth = max(0, self.footer_depth - 1)

class OwnerIdentityTests(unittest.TestCase):
    def test_sitemap_pages_have_exactly_one_localized_footer_signature(self):
        for name in identity.site_pages():
            with self.subTest(page=name):
                c = (ROOT / name).read_text(encoding='utf-8'); lang = identity.lang_for(name)
                self.assertEqual(c.count(identity.SIG_START), 1); self.assertEqual(c.count(identity.SIG_END), 1)
                self.assertEqual(c.count(identity.STYLE_START), 1); self.assertEqual(c.count(identity.STYLE_END), 1)
                self.assertEqual(identity.transform(c, name), c)
                block = c.split(identity.SIG_START,1)[1].split(identity.SIG_END,1)[0]
                _,_,person,role,regalia,_,labels = identity.REG[lang]
                for token in (person,role,*regalia,*labels):
                    # Generator escapes text, so decode step using html.unescape.
                    from html import unescape
                    self.assertIn(token, unescape(block))
                p = SignatureParser(); p.feed(c)
                self.assertEqual(p.signatures,1); self.assertTrue(p.in_footer)
                self.assertEqual(p.links, identity.hrefs(lang))
    def test_practice_links_have_valid_targets_and_anchors(self):
        for lang in identity.REG:
            for href in identity.hrefs(lang):
                with self.subTest(href=href):
                    u = urlsplit(href); target = ROOT / u.path.lstrip('/')
                    self.assertTrue(target.is_file())
                    if u.fragment:
                        p = SignatureParser(); p.feed(target.read_text(encoding='utf-8')); self.assertIn(u.fragment,p.ids)
    def test_verification_files_are_outside_generator_scope(self):
        pages = identity.site_pages()
        for p in list(ROOT.glob('google*.html'))+list(ROOT.glob('yandex*.html')):
            self.assertNotIn(p.name,pages)
            self.assertNotIn(identity.SIG_START,p.read_text(encoding='utf-8'))
    def test_full_practice_lists_on_home_general_price_contacts(self):
        for lang in identity.REG:
            for slug in ('index.html','predstavitelstvo-v-sude-moskva.html','stoimost-sudebnogo-predstavitelstva-moskva.html','kontakty.html'):
                name=slug if lang=='ru' else f'{lang}/{slug}'
                with self.subTest(page=name):
                    c=(ROOT/name).read_text(encoding='utf-8')
                    before=c.split(identity.SIG_START)[0]
                    self.assertTrue(all(h in before for h in identity.hrefs(lang)), f'Incomplete primary list: {name}')

if __name__ == '__main__': unittest.main()
