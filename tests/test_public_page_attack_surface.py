"""Guard public pages against new lead-capture and script injection paths.

This is a source-repository safeguard, not a guarantee about REG.RU,
the visitor's device, MAX or other third-party infrastructure.
"""
from html.parser import HTMLParser
import hashlib
from pathlib import Path
from urllib.parse import urlparse, unquote
from xml.etree import ElementTree
import unittest

from scripts.editorial_max import (reviewed_editorial_max, owner_max_count, approved_catalogue_section,
    CATALOGUE_LABELS as MAX_CATALOGUE_LABELS, CATALOGUE_CHANNEL, CATALOGUE_POST, CATALOGUE_POST_TITLE)
from scripts.editorial_telegram import (approved_note, reviewed_editorial_telegram, CATALOGUES, LINK, URL,
                                        approved_post, POST_URL, POST_OPEN_TAG, POST_TITLE, POST_LABELS, POSTS, post_open_tag)
from scripts.editorial_whatsapp import approved_whatsapp_note, reviewed_editorial_whatsapp, note_for, card_for, URL as WA_URL

ROOT = Path(__file__).resolve().parents[1]
HOST = "xn--80aafwvmkbibjcl2m.xn--p1ai"
INTAKE_PILOT_PAGES = {
    "index.html", "predstavitelstvo-v-sude-moskva.html",
    "semeynye-spory-yurist-moskva.html", "zhilishchnye-spory-yurist-moskva.html",
    "nasledstvennye-spory-yurist-moskva.html", "arbitrazhnye-spory-yurist-moskva.html",
    "zemelnye-spory-yurist-moskva.html", "pensionnye-spory-sfr-sud-moskva.html",
    "voennye-spory-vyplaty-semyam-moskva.html",
}


class PublicSurface(HTMLParser):
    def __init__(self, path=None, source=""):
        super().__init__(convert_charrefs=True)
        self.path = path
        self.source = source
        self.alerts = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        attr = {key.lower(): (value or "") for key, value in attrs}
        if tag == "a" and attr.get("href"):
            self.links.append(attr["href"])
        for key in ("href", "src", "action", "data-href"):
            value = attr.get(key, "").strip()
            parsed = urlparse(value)
            host = (parsed.hostname or "").lower()
            blocked = ("t.me", "telegram.me", "telegram.org", "wa.me", "whatsapp.com")
            if parsed.scheme in {"tg", "whatsapp"} or any(host == h or host.endswith("." + h) for h in blocked):
                if not (reviewed_editorial_telegram(self.path, self.source, tag, key, attr, self.get_starttag_text(), len(attrs) == len(attr))
                        or reviewed_editorial_whatsapp(self.path, self.source, tag, key, attr, self.get_starttag_text(), len(attrs) == len(attr))):
                    self.alerts.append("disabled messenger URL")
        if tag in {"a", "area"} and attr.get("href", "").strip().lower().startswith(("javascript:", "data:", "vbscript:")):
            self.alerts.append("unsafe link protocol")
        if tag in {"a", "area"} and attr.get("target", "").lower() == "_blank":
            rel = set(attr.get("rel", "").lower().split())
            if "noopener" not in rel and "noreferrer" not in rel:
                self.alerts.append("external tab without noopener/noreferrer")
        if tag == "script" and attr.get("src"):
            # Yandex Metrika is injected by the existing consent-gated
            # loader only. No new synchronous external scripts are allowed.
            analytics_src="/assets/analytics-consent-v2.js?v="+hashlib.sha256((ROOT/"analytics-consent.js").read_bytes()).hexdigest()[:12]
            analytics_ok=attr == {"src":analytics_src,"defer":"","id":"analytics-consent-script","data-metrika-id":"113668938"}
            if not (analytics_ok or (self.path in INTAKE_PILOT_PAGES and attr == {"src": "/assets/intake-assistant.js", "defer": ""})):
                self.alerts.append("unreviewed script src: " + attr["src"][:140])
        if tag in {"iframe", "frame", "frameset", "object", "embed", "base", "form"}:
            self.alerts.append("unexpected HTML element: " + tag)
        if tag == "meta" and attr.get("http-equiv", "").lower() in {"refresh", "set-cookie"}:
            self.alerts.append("unexpected meta redirect / cookie setter")
        if tag == "input" and attr.get("type", "text").lower() in {"password", "email", "tel", "file", "hidden"}:
            self.alerts.append("unexpected personal-data input: " + attr["type"])


class PublicPageAttackSurfaceTests(unittest.TestCase):
    def test_all_sitemap_pages_have_no_unreviewed_script_or_capture_surface(self):
        sitemap = ElementTree.parse(ROOT / "sitemap.xml").getroot()
        paths = []
        for item in sitemap:
            node = item.find("{*}loc")
            if node is None or not node.text:
                continue
            url = urlparse(node.text.strip())
            self.assertEqual(url.scheme, "https")
            self.assertEqual(url.hostname, HOST)
            relpath = unquote(url.path.lstrip("/") or "index.html")
            if relpath in {"en/", "zh/", "ar/"}:
                relpath += "index.html"
            local = (ROOT / relpath).resolve()
            self.assertTrue(local.is_relative_to(ROOT), "URL escapes source tree")
            self.assertTrue(local.is_file(), "Missing page " + relpath)
            paths.append(local)
            with self.subTest(page=relpath):
                source = local.read_text(encoding="utf-8")
                checker = PublicSurface(relpath, source)
                checker.feed(source)
                self.assertEqual(checker.alerts, [], "Unexpected browser injection or interception path")
        self.assertEqual(len(paths), len(set(paths)), 'Duplicate sitemap page')
        self.assertGreaterEqual(len(paths), 52, 'Sitemap lost public pages')

    def test_telegram_editorial_exception_is_exact(self):
        page = "publikatsii-i-nauchnye-raboty.html"
        heading, label = CATALOGUES[page]
        approved = f'<section id="professional"><h2>{heading}</h2><p class="note">{label}: {LINK}.</p></section>'
        checker = PublicSurface(page, approved)
        checker.feed(approved)
        self.assertEqual(checker.alerts, [])
        self.assertIsNone(approved_note(page, "<!--" + approved + "-->"))
        for path, source in [
            ("index.html", approved),
            (page, LINK),
            (page, approved + LINK),
            (page, approved + LINK.replace('https://t.me/', 'https://t&#46;me/')),
            (page, '<!--' + approved + '-->' + LINK.replace('https://t.me/', 'https://t&#46;me/')),
            (page, approved.replace('href="' + URL + '"', 'href="' + URL + '" href="' + URL + '"')),
            (page, approved.replace('href="' + URL + '"', 'href="https://evil.example/" href="' + URL + '"')),
            (page, approved.replace('target="_blank"', 'target="_self"')),
            (page, approved.replace(URL, URL + '?start=whatever')),
            (page, approved.replace(URL, 'https://t.me/+private')),
            (page, approved.replace(URL, 'https://wa.me/79999999999')),
            (page, approved.replace(f'<a href="{URL}"', f'<a data-href="{URL}"')),
        ]:
            with self.subTest(path=path, source=source):
                checker = PublicSurface(path, source)
                checker.feed(source)
                self.assertIn("disabled messenger URL", checker.alerts)

    def test_only_exact_verified_telegram_post_in_catalogue_card(self):
        for page, (heading, label) in CATALOGUES.items():
            prior = f'<p class="note">{label}: {LINK}.</p>'
            post_link = POST_OPEN_TAG + POST_LABELS[page] + '</a>'
            card = ('<section class="card platform" id="platform-16"><h3 lang="en">Telegram</h3>'
                    '<ul class="publist"><li class="pubitem">'
                    f'<h4 lang="ru" dir="ltr">{POST_TITLE}</h4>'
                    f'<p>{post_link}</p></li></ul></section>')
            approved = f'<section id="professional"><h2>{heading}</h2>{prior}{card_for(page)}{card}</section>'
            self.assertTrue(approved_post(page, approved))
            checker = PublicSurface(page, approved); checker.feed(approved)
            self.assertEqual(checker.alerts, [])
            cases = [
                ("index.html", approved),
                (page, post_link),
                (page, approved + post_link),
                (page, approved + post_link.replace("t.me", "t&#46;me")),
                (page, approved.replace(POST_URL, POST_URL + "?start=whatever")),
                (page, approved.replace(POST_URL, POST_URL + "#fragment")),
                (page, approved.replace(POST_URL, URL + "/7")),
                (page, approved.replace(POST_URL, "https://t.me/+private")),
                (page, approved.replace(POST_URL, "https://t&#46;me/fatima_rustamova_pravo/6")),
                (page, approved.replace(POST_URL, "https://t.me/fatima_rustamova_pravo/&#54;")),
                (page, approved.replace(POST_OPEN_TAG, POST_OPEN_TAG.replace("href=", "data-href="))),
                (page, approved.replace(POST_OPEN_TAG, POST_OPEN_TAG.replace("href=", f'href="{POST_URL}" href='))),
                (page, approved.replace('id="platform-16"', 'id="platform-15"')),
                (page, approved.replace(POST_TITLE, "Unreviewed title")),
                (page, approved.replace(f"<p>{post_link}</p>", f'</li><li class="pubitem"><p>{post_link}</p>')),
                (page, approved.replace(card, '</section>' + card)),
                (page, approved.replace(card, '<!--' + card + '-->') + post_link),
            ]
            for path, source in cases:
                with self.subTest(path=path, source=source):
                    self.assertFalse(approved_post(path, source))
                    checker = PublicSurface(path, source); checker.feed(source)
                    self.assertIn("disabled messenger URL", checker.alerts)
            # Even alongside the approved publication, arbitrary messenger URLs are blocked.
            for extra in [URL + "/7", "https://t.me/+private", "https://wa.me/79999999999"]:
                source = approved + f'<a href="{extra}">extra</a>'
                checker = PublicSurface(page, source); checker.feed(source)
                self.assertIn("disabled messenger URL", checker.alerts)

    def test_two_exact_telegram_posts_and_second_post_mutations(self):
        for page, (heading, label) in CATALOGUES.items():
            links = {url: post_open_tag(url) + POST_LABELS[page] + "</a>" for url in POSTS}
            cards = "".join(f'<li class="pubitem"><h4 lang="ru" dir="ltr">{POSTS[url]}</h4><p>{link}</p></li>' for url, link in links.items())
            source = f'<section id="professional"><h2>{heading}</h2><p class="note">{label}: {LINK}.</p><section class="card platform" id="platform-16"><ul class="publist">{cards}</ul></section></section>'
            self.assertTrue(all(approved_post(page, source, url) for url in POSTS))
            checker = PublicSurface(page, source); checker.feed(source)
            self.assertEqual(checker.alerts, [])
            url = next(u for u in POSTS if u != POST_URL)
            for bad in (source + links[url], source + links[url].replace("t.me", "t&#46;me"), source.replace(url, url + "?q=1"), source.replace(url, url.replace("/9", "/7")), source.replace(POSTS[url], "Unreviewed"), source.replace(post_open_tag(url), post_open_tag(url).replace('href=', 'data-href='))):
                checker = PublicSurface(page, bad); checker.feed(bad)
                self.assertIn("disabled messenger URL", checker.alerts)

    def test_whatsapp_editorial_exception_is_exact(self):
        for page, (heading, label) in CATALOGUES.items():
            prior = f'<p class="note">{label}: {LINK}.</p>'
            note = note_for(page)
            card = card_for(page)
            approved = f'<section id="professional"><h2>{heading}</h2>{prior}{card}</section>'
            self.assertEqual(approved_whatsapp_note(page, approved), note)
            checker = PublicSurface(page, approved); checker.feed(approved)
            self.assertEqual(checker.alerts, [])
            self.assertIsNone(approved_whatsapp_note(page, '<!--' + approved + '-->'))
            for path, source in [
                ('index.html', approved),
                (page, note),
                (page, approved + note),
                (page, approved + note.replace('chat.whatsapp.com', 'chat&#46;whatsapp.com')),
                (page, approved.replace(WA_URL, WA_URL + '?x=1')),
                (page, approved.replace(WA_URL, 'https://chat.whatsapp.com/privateGroup')),
                (page, approved.replace(WA_URL, 'https://wa.me/79999999999')),
                (page, approved.replace(WA_URL, 'https://www.chat.whatsapp.com/privateGroup')),
                (page, approved.replace(note, note.replace('target="_blank"', 'target="_self"'))),
                (page, approved.replace(note, note.replace('rel="noopener noreferrer"', 'rel="noopener"'))),
                (page, approved.replace(note, note.replace('href="'+WA_URL+'"', 'href="'+WA_URL+'" href="'+WA_URL+'"'))),
                (page, approved.replace(note, note.replace('href="'+WA_URL+'"', 'data-href="'+WA_URL+'"'))),
                (page, approved.replace(prior+card, prior+'</section>'+card)),
                (page, approved.replace(card, note)),  # former inline location is no longer approved
                (page, approved.replace('id="platform-18"','id="elsewhere"')),
                (page, approved.replace(card, card.replace('</section>','<p>unapproved change</p></section>'))),
                (page, approved + card),
            ]:
                with self.subTest(page=page,path=path,source=source):
                    self.assertIsNone(approved_whatsapp_note(path, source))
                    checker = PublicSurface(path, source); checker.feed(source)
                    self.assertIn('disabled messenger URL', checker.alerts)

    def test_local_intake_script_allowlist_is_exact(self):
        for path in INTAKE_PILOT_PAGES:
            page = (ROOT / path).read_text(encoding="utf-8")
            self.assertEqual(page.count('<script defer src="/assets/intake-assistant.js"></script>'), 1)
        for src in ["https://example.com/intake-assistant.js", "/assets/other.js", "/assets/intake-assistant.js?test=1"]:
            checker = PublicSurface("index.html")
            checker.feed(f'<script defer src="{src}"></script>')
            self.assertTrue(checker.alerts)
        checker = PublicSurface("privacy-policy.html")
        checker.feed('<script defer src="/assets/intake-assistant.js"></script>')
        self.assertTrue(checker.alerts)

    def test_home_contact_channels_remain_approved(self):
        home = PublicSurface()
        home.feed((ROOT / "index.html").read_text(encoding="utf-8"))
        phone = "tel:+79099282398"
        max_link = "https://max.ru/u/f9LHodD0cOJXOThelfL4zEZsDHL2apF2b_WxxjVt948nXhHX6XZt-opsspM"
        self.assertIn(phone, home.links, "Main phone contact removed or changed")
        self.assertIn(max_link, home.links, "Main MAX contact removed or changed")
        business_email = "mailto:rustamovaf46@gmail.com"
        self.assertIn(business_email, home.links, "Approved public business email missing")
        self.assertNotIn("https://t.me/+ZZqxguqXeXNjZDJi", home.links, "Disabled Telegram group resurfaced")
        for href in home.links:
            if href.startswith(("tel:", "sms:", "mailto:")):
                self.assertIn(href, {phone, business_email}, "Unexpected direct contact destination")
            if urlparse(href).hostname == "max.ru":
                self.assertEqual(href, max_link, "Unexpected MAX contact destination")

    def test_exact_native_max_catalogue_links_only(self):
        owner = "https://max.ru/u/f9LHodD0cOJXOThelfL4zEZsDHL2apF2b_WxxjVt948nXhHX6XZt-opsspM"
        for page in MAX_CATALOGUE_LABELS:
            source = (ROOT / page).read_text(encoding="utf-8")
            section = approved_catalogue_section(page)
            checker = PublicSurface(page, source)
            checker.feed(source)
            self.assertEqual(source.count(section), 1)
            for url in (CATALOGUE_CHANNEL, CATALOGUE_POST):
                self.assertEqual(checker.links.count(url), 1)
                self.assertTrue(reviewed_editorial_max(page, source, url))
                self.assertFalse(reviewed_editorial_max("index.html", source, url))
                self.assertFalse(reviewed_editorial_max(page, source, url + "?x=1"))
                self.assertFalse(reviewed_editorial_max(page, source, url.replace("max.ru", "www.max.ru")))
                for bad_source in (
                    source.replace(section, ""),
                    source.replace('id="platform-17"', 'id="unreviewed-platform"', 1),
                    source.replace('id="professional"', 'id="other"', 1),
                    source.replace(CATALOGUE_POST_TITLE, "Unreviewed title", 1),
                    source + f'<a href="{url}">duplicate</a>',
                    source + f'<a href="{url.replace("max.ru", "max&#46;ru")}">escaped duplicate</a>',
                    source.replace(f'href="{url}"', f'href="{url}?x=1"', 1),
                ):
                    self.assertFalse(reviewed_editorial_max(page, bad_source, url))
            self.assertEqual(owner_max_count(page, source, checker.links, owner), 3)
            for bad in (CATALOGUE_CHANNEL + "/private", "https://max.ru/other-channel",
                        CATALOGUE_POST + "?x=1", "https://www.max.ru/channel_fatima_rustamova_pravo"):
                with self.assertRaises(ValueError):
                    owner_max_count(page, source, checker.links + [bad], owner)

    def test_all_public_pages_reject_unapproved_contact_destinations(self):
        phone = "tel:+79099282398"
        max_link = "https://max.ru/u/f9LHodD0cOJXOThelfL4zEZsDHL2apF2b_WxxjVt948nXhHX6XZt-opsspM"
        email = "mailto:missis.sergeewna2016@yandex.ru"
        sitemap = ElementTree.parse(ROOT / "sitemap.xml").getroot()
        for item in sitemap:
            node = item.find("{*}loc")
            if node is None or not node.text:
                continue
            path = unquote(urlparse(node.text.strip()).path.lstrip("/") or "index.html")
            if path in {"en/", "zh/", "ar/"}:
                path += "index.html"
            checker = PublicSurface()
            source = (ROOT / path).read_text(encoding="utf-8")
            checker.feed(source)
            for href in checker.links:
                with self.subTest(page=path, href=href):
                    scheme = urlparse(href).scheme.lower()
                    if scheme in {"tel", "sms", "mailto"}:
                        parsed = urlparse(href)
                        email_domain = parsed.path.rsplit("@", 1)[-1].lower()
                        # Court-directory pages may expose the court's own official mailbox;
                        # this must never broaden the approved contacts on other site pages.
                        official_court_domains = {
                            "sudrf.ru",
                            "msksud.ru",
                            "arbitr.ru",
                            "mos-gorsud.ru",
                            "movs.ru",
                        }
                        official_court_email = (
                            scheme == "mailto"
                            and path.startswith(("sud-msk-", "sud-mo-"))
                            and any(
                                email_domain == domain or email_domain.endswith("." + domain)
                                for domain in official_court_domains
                            )
                        )
                        self.assertTrue(
                            href in {phone, email, "mailto:rustamovaf46@gmail.com"} or official_court_email,
                            "Unapproved direct contact destination",
                        )
                    if urlparse(href).hostname == "max.ru" and not reviewed_editorial_max(path, source, href):
                        self.assertEqual(href, max_link, "Unapproved MAX destination")

    def test_consent_guard_is_the_only_yandex_loader(self):
        script = (ROOT / "analytics-consent.js").read_text(encoding="utf-8")
        self.assertIn("if (started || choice !== 'accepted') return;", script)
        self.assertIn("https://mc.yandex.ru/metrika/tag.js?id=113668938", script)
        self.assertIn("rustamova_analytics_consent_v1", script)


if __name__ == "__main__":
    unittest.main()
