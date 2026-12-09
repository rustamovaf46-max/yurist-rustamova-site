"""Static owner-contact coverage; no service requests or account lookups."""
from html import escape
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = spec_from_file_location("contact_channels", ROOT / "scripts/install-contact-channels.py")
contacts = module_from_spec(spec)
spec.loader.exec_module(contacts)

class ContactChannelTests(unittest.TestCase):
    def test_sitemap_contact_groups_and_generator_idempotence(self):
        channels = contacts.load_channels()
        for name in contacts.site_pages():
            with self.subTest(page=name):
                current = (ROOT / name).read_text(encoding="utf-8")
                old = contacts.MANAGED.sub("", current)
                self.assertEqual(contacts.transform(current, name, channels)[0], current)
                prefix = "../" if Path(name).parent != Path(".") else ""
                style = contacts.STYLE.replace('href="', f'href="{prefix}')
                self.assertEqual(current.count(style), 1)
                self.assertEqual(((ROOT / name).parent / prefix / "assets/contact-channels.css").resolve(), ROOT / "assets/contact-channels.css")
                self.assertNotIn('href="/assets/contact-channels.css"', current)
                src = contacts.Source(old, Path(name).name == "privacy-policy.html")
                cursor = 0
                expected = []
                for key, group in src.groups.items():
                    menu = contacts.menu(src.lang, group["place"], channels, src.hrefs[key], Path(name).name == "kontakty.html")
                    if menu:
                        expected.append(menu)
                    for url in channels.values():
                        self.assertTrue(url in src.hrefs[key] or f'href="{escape(url, quote=True)}"' in menu, (name,key,url))
                found = contacts.MANAGED.findall(current)
                self.assertEqual(len(found), len(expected)+1)
                for menu in expected:
                    self.assertIn(contacts.START+menu+contacts.END, found)
                # Changes come entirely from the contact CSS and additive managed link blocks.
                for segment in found:
                    self.assertNotIn("<script", segment.lower())
                    self.assertNotIn("<form", segment.lower())
                if name == "privacy-policy.html":
                    self.assertEqual(re.search(r"<main\b.*?</main>", current, re.S)[0],
                                     re.search(r"<main\b.*?</main>", old, re.S)[0])
                for affiliate, link in re.findall(r'(<a[^>]+href=["\'](mailto:[^"\']+)["\'][^>]*>)', old, re.I):
                    self.assertIn(affiliate, current)
                    self.assertIn(link, current)

    def test_group_not_used_as_a_personal_chat_and_hosts_restricted(self):
        import json
        import tempfile
        good = contacts.load_channels()
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            (home/"data").mkdir()
            cfg = home/"data/contact-channels.json"
            for bad in [{"telegram_direct": good["telegram_group"]},
                        {"whatsapp": "https://evil.example/79099282398"},
                        {"business_email": "mailto:test@example.com?subject=test"}]:
                cfg.write_text(json.dumps({**good, **bad}))
                with self.assertRaises(ValueError):
                    contacts.load_channels(home)
            cfg.write_text(json.dumps({**good, "telegram_direct":"https://t.me/fatima_test", "whatsapp":"https://wa.me/79999999999"}))
            channels = contacts.load_channels(home)
            menu = contacts.menu("ru", "normal", channels, set(), False)
            self.assertIn('Telegram-группа', menu)
            self.assertIn('Telegram: написать', menu)
            self.assertIn("WhatsApp", menu)

if __name__ == "__main__":
    unittest.main()
