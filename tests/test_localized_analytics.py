"""Static checks for all public translation pages and optional analytics assets."""
import importlib.util
import re
import hashlib
from pathlib import Path
import unittest
from urllib.parse import urlparse
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('install',ROOT/'scripts/install-analytics.py')
install=importlib.util.module_from_spec(spec);spec.loader.exec_module(install)
class LocalizedAnalytics(unittest.TestCase):
    def test_sitemap_preserved_and_all_pages_covered(self):
        sm=[x.text for x in ET.parse(ROOT/'sitemap.xml').findall('.//{*}loc')]
        self.assertEqual(len(sm),len(set(sm)))
        for u in sm:
            path=urlparse(u).path.lstrip('/') or 'index.html'
            if path in ('en/','zh/','ar/'): path+='index.html'
            p=ROOT/path
            self.assertTrue(p.is_file(),path)
            self.assertEqual(install.transform(p.read_text(),path),p.read_text(),path)
    def test_all_languages_have_single_versioned_script_and_disclosures(self):
        for p in install.pages():
            path=p.relative_to(ROOT).as_posix()
            lang=path.split('/')[0] if '/' in path else 'ru'
            s=p.read_text()
            self.assertEqual(s.count('id="analytics-consent-script"'),1,path)
            self.assertEqual(len(re.findall(r'<(?:a|button)\b[^>]*data-analytics-settings',s)),1,path)
            self.assertIn(install.asset_href(install.JS),s,path)
            self.assertNotIn('https://mc.yandex.ru/metrika/tag.js',s,path)
            self.assertNotIn('Localized analytics pilot start',s,path)
            self.assertNotRegex(s,r'<(?:link|img|script)\b[^>]*(?:src|href)="https://mc\.yandex\.ru')
            if lang!='ru':
                self.assertIn(f'href="/{lang}/privacy-policy.html"',s,path)
                self.assertIn(f'href="/{lang}/analytics-consent.html"',s,path)
    def test_seo_audit_exempts_only_exact_six_legal_disclosures(self):
        from scripts.seo_audit import UTILITY_NO_INDEX
        expected={f"{lang}/{slug}.html" for lang in ("en","zh","ar") for slug in ("analytics-consent","privacy-policy")}
        self.assertEqual(UTILITY_NO_INDEX,expected)
        sm=(ROOT/'sitemap.xml').read_text()
        for rel in expected:
            self.assertNotIn('/'+rel+'</loc>',sm)
            self.assertIn('name="robots" content="noindex,follow"',(ROOT/rel).read_text())
    def test_marker_counts_exclude_same_six_nonindex_disclosures(self):
        script=(ROOT/'scripts/reg-ru-deploy.sh').read_text()
        counts=[line for line in script.splitlines() if 'find "$SRC_DIR/en"' in line or 'find "$SITE_DIR/en"' in line]
        self.assertEqual(len(counts),2)
        for line in counts:
            self.assertIn("! -name privacy-policy.html ! -name analytics-consent.html",line)
    def test_disclosure_distinguishes_expiring_consent_from_persisted_refusal(self):
        proofs={'ru':'до очистки данных сайта','en':'site data are cleared','zh':'清除网站浏览器数据','ar':'تمحى بيانات الموقع من المتصفح'}
        for lang,text in proofs.items():
            for slug in ('privacy-policy','analytics-consent'):
                p=ROOT/(lang if lang!='ru' else '')/(slug+'.html')
                self.assertIn(text,p.read_text(),str(p))
    def test_local_policy_not_indexed_and_same_origin_assets(self):
        sm=(ROOT/'sitemap.xml').read_text()
        for lang in install.LANGS:
            for slug in ('privacy-policy','analytics-consent'):
                p=ROOT/lang/(slug+'.html');s=p.read_text()
                self.assertIn('name="robots" content="noindex,follow"',s)
                self.assertNotIn(f'/{lang}/{slug}.html</loc>',sm)
                self.assertIn('113668938',s)
                self.assertIn('localized-contact-v2',s)
                self.assertIn('data-analytics-settings',s)
        for source in (install.JS,install.CSS):
            asset=ROOT/'assets'/install.asset_name(source)
            self.assertEqual(source.read_bytes(),asset.read_bytes())
if __name__=='__main__':unittest.main()
