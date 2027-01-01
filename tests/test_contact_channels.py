"""Static owner-contact coverage; no service requests or account lookups."""
from html import escape, unescape
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import re
import unittest

from scripts.editorial_telegram import (approved_note, approved_post, POST_OPEN_TAG,
                                        POST_LABELS, POST_URL, POST_TITLE, CATALOGUES, LINK, POSTS, post_open_tag)
from scripts.editorial_whatsapp import approved_whatsapp_note

ROOT = Path(__file__).resolve().parents[1]
spec = spec_from_file_location("contact_channels", ROOT / "scripts/install-contact-channels.py")
contacts = module_from_spec(spec)
spec.loader.exec_module(contacts)

# Preserve the independent full-source check after removing only structurally reviewed citations.
DISABLED_MESSENGER = r"(?i)(?:https?://|//)(?:www\.)?(?:t\.me|telegram\.(?:me|org)|wa\.me|(?:[a-z0-9-]+\.)*whatsapp\.com)(?:/|[?#]|$)|(?:tg|whatsapp):"

def without_reviewed_editorial_citations(page, text):
    note = approved_note(page, text)
    wa_note = approved_whatsapp_note(page, text)
    posts = [url for url in POSTS if approved_post(page, text, url)]
    if note:
        text = text.replace(note, "", 1)
    if wa_note:
        text = text.replace(wa_note, "", 1)
    for url in posts:
        text = text.replace(post_open_tag(url) + POST_LABELS[page] + "</a>", "", 1)
    return unescape(text)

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

    def test_only_approved_email_is_allowed_no_disabled_messenger_reactivation(self):
        import json
        import tempfile
        good = contacts.load_channels()
        self.assertEqual(set(good), {"business_email"})
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            (home/"data").mkdir()
            cfg = home/"data/contact-channels.json"
            for bad in [{"telegram_group": "https://t.me/+example"},
                        {"telegram_direct": "https://t.me/example"},
                        {"whatsapp": "https://wa.me/79999999999"},
                        {"business_email": "mailto:test@example.com?subject=test"}]:
                cfg.write_text(json.dumps({**good, **bad}))
                with self.assertRaises(ValueError):
                    contacts.load_channels(home)
            cfg.write_text(json.dumps(good))
            channels = contacts.load_channels(home)
            menu = contacts.menu("ru", "normal", channels, set(), False)
            self.assertIn('Эл. почта', menu)
            self.assertNotRegex(menu, r"(?i)telegram|whatsapp|t\.me/|wa\.me/")

    def test_exact_telegram_post_exclusion_preserves_full_source_guard(self):
        for page, (heading, label) in CATALOGUES.items():
            prior = f'<p class="note">{label}: {LINK}.</p>'
            post = POST_OPEN_TAG + POST_LABELS[page] + '</a>'
            card = ('<section class="card platform" id="platform-16"><ul class="publist">'
                    f'<li class="pubitem"><h4 lang="ru" dir="ltr">{POST_TITLE}</h4>'
                    f'<p>{post}</p></li></ul></section>')
            approved = f'<section id="professional"><h2>{heading}</h2>{prior}{card}</section>'
            self.assertNotRegex(without_reviewed_editorial_citations(page, approved), DISABLED_MESSENGER)
            for path, source in [
                ("index.html", approved),
                (page, approved + post),
                (page, approved + post.replace("t.me", "t&#46;me")),
                (page, approved + "https://t.me/+private"),
                (page, approved + "https://wa.me/79999999999"),
                (page, approved.replace(POST_URL, POST_URL + "?start=unexpected")),
                (page, approved.replace(POST_URL, "https://t.me/fatima_rustamova_pravo/7")),
                (page, approved.replace(card, "</section>" + card)),
            ]:
                with self.subTest(path=path, source=source):
                    self.assertRegex(without_reviewed_editorial_citations(path, source), DISABLED_MESSENGER)

    def test_two_exact_telegram_citations_only(self):
        for page, (heading, label) in CATALOGUES.items():
            links = {url: post_open_tag(url) + POST_LABELS[page] + "</a>" for url in POSTS}
            cards = "".join(f'<li class="pubitem"><h4 lang="ru" dir="ltr">{POSTS[url]}</h4><p>{link}</p></li>' for url, link in links.items())
            source = f'<section id="professional"><h2>{heading}</h2><p class="note">{label}: {LINK}.</p><section class="card platform" id="platform-16"><ul class="publist">{cards}</ul></section></section>'
            self.assertNotRegex(without_reviewed_editorial_citations(page, source), DISABLED_MESSENGER)
            url = next(u for u in POSTS if u != POST_URL)
            for bad in (source + links[url], source.replace(url, url + "?x=1"), source.replace(POSTS[url], "wrong title"), source.replace(url, url.replace("/9", "/7")), source + links[url].replace("t.me", "t&#46;me")):
                self.assertRegex(without_reviewed_editorial_citations(page, bad), DISABLED_MESSENGER)

    def test_all_deployed_pages_and_public_ai_index_exclude_disabled_messenger_links(self):
        public = set(ROOT.glob("*.html"))
        for language in ("en", "zh", "ar"):
            public.update((ROOT / language).glob("*.html"))
        public.add(ROOT / "llms.txt")
        for p in public:
            with self.subTest(page=p.relative_to(ROOT)):
                text = p.read_text(encoding="utf-8")
                self.assertNotRegex(without_reviewed_editorial_citations(p.relative_to(ROOT).as_posix(), text), DISABLED_MESSENGER)
        # Every canonical service contact remains reachable after regeneration.
        for name in contacts.site_pages():
            s = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn(contacts.PHONE, s, name)
            self.assertIn(contacts.MAX, s, name)

if __name__ == "__main__":
    unittest.main()
