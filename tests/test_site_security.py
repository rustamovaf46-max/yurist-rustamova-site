"""Fail-closed source checks: do not deploy privacy/security promises without rules.

These tests are static invariants only. Production header verification happens in
scripts/reg-ru-deploy.sh and in the live probe workflow.
"""
from pathlib import Path
import re
import subprocess
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]

class SiteSecurityTests(unittest.TestCase):
    def test_apache_security_block_is_unique_and_scoped(self):
        source = (ROOT / ".htaccess").read_text("utf-8")
        self.assertEqual(source.count("# BEGIN ZEUS SECURITY"), 1)
        self.assertEqual(source.count("# END ZEUS SECURITY"), 1)
        self.assertIn("Header always set X-Frame-Options \"DENY\"", source)
        self.assertIn("Header always set X-Content-Type-Options \"nosniff\"", source)
        self.assertIn("Header always set Referrer-Policy", source)
        self.assertIn("Header always set Content-Security-Policy", source)
        self.assertIn("frame-ancestors 'none'", source)
        self.assertIn("object-src 'none'", source)
        self.assertIn("Header always set Strict-Transport-Security", source)
        self.assertIn("RewriteRule (^|/)\\.env", source)
        self.assertIn("RewriteRule \\.(sql|sqlite|db|bak|old|", source)
        self.assertNotIn("RewriteRule (^|/)\\.well-known", source)
        self.assertIn("BEGIN ZEUS CANONICAL", source)
        self.assertIn("R=301", source)

    def test_deployer_does_not_ignore_updated_security_rules(self):
        script = (ROOT / "scripts/reg-ru-deploy.sh").read_text("utf-8")
        result = subprocess.run(["sh", "-n", str(ROOT / "scripts/reg-ru-deploy.sh")],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("install_security_rules()", script)
        # Regression: enforce exact shell commands, not mere shell syntax.
        expected_markers = (
            "source_begin=$(grep -c '^# BEGIN ZEUS SECURITY$' \"$source_file\" || true)",
            "source_end=$(grep -c '^# END ZEUS SECURITY$' \"$source_file\" || true)",
            "target_begin=$(grep -c '^# BEGIN ZEUS SECURITY$' \"$target_file\" || true)",
            "target_end=$(grep -c '^# END ZEUS SECURITY$' \"$target_file\" || true)",
        )
        for command in expected_markers:
            self.assertEqual(script.count(command), 1, 'Malformed security grep: ' + command)
        self.assertNotIn('SECURITY — записывать ПОСЛЕ', script)
        self.assertIn("install_security_rules\n", script)
        self.assertIn("security_headers_verified=$SECURITY_APPLIED", script)
        self.assertIn("SECURITY_APPLIED=yes", script)
        self.assertIn("security block rolled back", script)
        self.assertIn("sed '/^# BEGIN ZEUS SECURITY$/,/^# END ZEUS SECURITY$/d'", script)
        self.assertIn("grep -q '^x-frame-options: deny'", script)
        self.assertIn("grep -q '^x-content-type-options: nosniff'", script)
        self.assertIn('cp -p "$backup" "$target_file"', script)

    def test_privacy_policy_is_factual_and_consent_unchanged(self):
        policy = (ROOT / "privacy-policy.html").read_text("utf-8")
        for anchor in ('id="security"', 'id="copyright"', 'id="anti-fraud"', 'id="analytics"'):
            self.assertIn(anchor, policy)
        self.assertIn("24.11.2026", policy)
        self.assertIn("113668938", policy)
        self.assertIn("нет общедоступной базы клиентов", policy)
        self.assertIn("технически невозможно", policy)
        self.assertIn("не передаются через его интерфейс", policy)
        self.assertNotIn("<form ", policy.lower())
        self.assertIn("analytics-consent-script", policy)
        self.assertIn("Без аналитики", policy)

    def test_home_has_clear_links_and_not_a_client_form(self):
        home = (ROOT / "index.html").read_text("utf-8")
        self.assertIn("/privacy-policy.html#security", home)
        self.assertIn("/privacy-policy.html#copyright", home)
        self.assertIn("© 2026", home)
        self.assertNotIn("<form ", home.lower())
        self.assertIn("href=\"tel:+79099282398\"", home)
        self.assertIn("https://max.ru/u/", home)

    def test_robots_sitemap_and_date_of_real_changes(self):
        robot = (ROOT / "robots.txt").read_text("utf-8")
        self.assertIn("Allow: /", robot)
        self.assertIn("Sitemap: https://xn--80aafwvmkbibjcl2m.xn--p1ai/sitemap.xml", robot)
        root = ET.parse(ROOT / "sitemap.xml").getroot()
        entries = {}
        count = 0
        for item in root:
            loc = item.find("{*}loc")
            mod = item.find("{*}lastmod")
            if loc is not None:
                count += 1
                self.assertNotIn(loc.text, entries, 'Duplicate sitemap URL')
                entries[loc.text] = mod.text if mod is not None else None
        self.assertEqual(len(entries), count)
        self.assertGreaterEqual(len(entries), 52, 'Sitemap unexpectedly lost existing URLs')
        # 26.12.2026: на главную добавлена ссылка на правовой мониторинг.
        self.assertEqual(entries["https://xn--80aafwvmkbibjcl2m.xn--p1ai/"], "2026-12-26")
        self.assertEqual(entries["https://xn--80aafwvmkbibjcl2m.xn--p1ai/novye-zakony-i-pravovye-razyasneniya.html"], "2026-12-27")
        # 02.01.2027: добавлен разбор спора о праве на гараж;
        # обновлены только существующие языковые каталоги, рубрики и библиотека.
        for lang in ("en", "zh", "ar"):
            self.assertEqual(entries[f"https://xn--80aafwvmkbibjcl2m.xn--p1ai/{lang}/"], "2027-01-02")
        # 02.01.2027: добавлена карточка гаражного спора.
        self.assertEqual(entries["https://xn--80aafwvmkbibjcl2m.xn--p1ai/sudebnaya-praktika-i-obraztsy.html"], "2027-01-02")
        for path in ("", "en/", "zh/", "ar/"):
            self.assertEqual(entries[f"https://xn--80aafwvmkbibjcl2m.xn--p1ai/{path}igor-krasnov-plenum-obratnaya-svyaz-regiony-2026.html"], "2026-12-25")
        for path in ("", "en/", "zh/", "ar/"):
            self.assertEqual(entries[f"https://xn--80aafwvmkbibjcl2m.xn--p1ai/{path}izmenenie-plana-restrukturizatsii-dolgov-grazhdanina-vs-2026.html"], "2026-12-26")
            # 30.12.2026: добавлена карточка Президиума ВС РФ № 14-ПВ26.
            self.assertEqual(entries[f"https://xn--80aafwvmkbibjcl2m.xn--p1ai/{path}praktika-vs-i-ks.html"], "2027-01-02")
            rubric = (ROOT / f"{path}praktika-vs-i-ks.html").read_text("utf-8")
            self.assertEqual(rubric.count('id="presidium-14-pv26"'), 1)
            self.assertIn('"dateModified":"2027-01-02"', rubric)
        for path in ("", "en/", "zh/", "ar/"):
            self.assertEqual(entries[f"https://xn--80aafwvmkbibjcl2m.xn--p1ai/{path}publichnyy-servitut-plata-za-inzhenernye-sooruzheniya-vs.html"], "2026-12-27")
            self.assertEqual(entries[f"https://xn--80aafwvmkbibjcl2m.xn--p1ai/{path}raschet-pri-uvolnenii-kompensatsiya-za-zaderzhku.html"], "2026-12-28")
        for path in ("", "en/", "zh/", "ar/"):
            self.assertEqual(entries[f"https://xn--80aafwvmkbibjcl2m.xn--p1ai/{path}dolgi-nasledodatelya-avtomobil-v-nasledstve.html"], "2026-12-29")
        for path in ("", "en/", "zh/", "ar/"):
            self.assertEqual(entries[f"https://xn--80aafwvmkbibjcl2m.xn--p1ai/{path}pereraschet-arendnoy-platy-za-federalnyy-zemelnyy-uchastok.html"], "2026-12-30")
            article = (ROOT / f"{path}pereraschet-arendnoy-platy-za-federalnyy-zemelnyy-uchastok.html").read_text("utf-8")
            keywords = re.search(r'<meta name="keywords" content="([^"]+)"', article).group(1).split(", ")
            social_tags = re.findall(r'<meta property="article:tag" content="([^"]+)"', article)
            self.assertEqual(social_tags, keywords, "New article must not inherit unrelated social metadata")
        # 31.12.2026: real garage-amnesty judgment and localized directories.
        for path in ("", "en/", "zh/", "ar/"):
            slug = "garazhnaya-amnistiya-krasnye-linii-vs-2026.html"
            self.assertEqual(entries[f"https://xn--80aafwvmkbibjcl2m.xn--p1ai/{path}{slug}"], "2026-12-31")
            article = (ROOT / f"{path}{slug}").read_text("utf-8")
            self.assertIn("6-КГ26-4-К2", article)
            self.assertIn("https://www.vsrf.ru/lk/practice/stor_pdf/2587678#page=1", article)
            keywords = re.search(r'<meta name="keywords" content="([^"]+)"', article).group(1).split(", ")
            self.assertEqual(re.findall(r'<meta property="article:tag" content="([^"]+)"', article), keywords)
            self.assertIn("garage-red-line-plan.png", article)
        # 01.01.2027: property registration following seller's revocation of power of attorney.
        for path in ("", "en/", "zh/", "ar/"):
            slug = "prodavec-otmenil-doverennost-registratsiya-nedvizhimosti-vs.html"
            self.assertEqual(entries[f"https://xn--80aafwvmkbibjcl2m.xn--p1ai/{path}{slug}"], "2027-01-01")
            article = (ROOT / f"{path}{slug}").read_text("utf-8")
            self.assertIn("18-КГ26-99-К4", article)
            self.assertIn("https://www.vsrf.ru/lk/practice/stor_pdf/2587680#page=1", article)
            self.assertIn("property-transfer-registration.png", article)
            keywords = re.search(r'<meta name="keywords" content="([^"]+)"', article).group(1).split(", ")
            self.assertEqual(re.findall(r'<meta property="article:tag" content="([^"]+)"', article), keywords)
            rubric = (ROOT / f"{path}praktika-vs-i-ks.html").read_text("utf-8")
            self.assertEqual(rubric.count(f'href="/{path}{slug}"'), 1)
        self.assertNotIn("prodavec-otmenil-doverennost-registratsiya-nedvizhimosti-vs.html", (ROOT / "index.html").read_text("utf-8"))
        # 02.01.2027: гаражный кооператив, проверка доказательств, четыре языка.
        for path in ("", "en/", "zh/", "ar/"):
            slug = "pravo-sobstvennosti-garazh-paevoi-vznos-gsk-vs-2026.html"
            self.assertEqual(entries[f"https://xn--80aafwvmkbibjcl2m.xn--p1ai/{path}{slug}"], "2027-01-02")
            article = (ROOT / f"{path}{slug}").read_text("utf-8")
            self.assertIn("5-КГ26-106-К2", article)
            self.assertIn("https://vsrf.ru/lk/practice/stor_pdf/2585296#page=1", article)
            self.assertIn("garage-share-documents.png", article)
            keywords = re.search(r'<meta name="keywords" content="([^"]+)"', article).group(1).split(", ")
            self.assertEqual(re.findall(r'<meta property="article:tag" content="([^"]+)"', article), keywords)
        self.assertNotIn("pravo-sobstvennosti-garazh-paevoi-vznos-gsk-vs-2026.html", (ROOT / "index.html").read_text("utf-8"))
        self.assertEqual(entries["https://xn--80aafwvmkbibjcl2m.xn--p1ai/privacy-policy.html"], "2026-11-24")

if __name__ == "__main__":
    unittest.main()

