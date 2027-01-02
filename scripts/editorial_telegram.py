"""Owner-approved public author-channel and publication citations, not contact or ad links.

The 30 December 2026 instruction adds a new public channel to the publication
catalogue only; the existing prohibition on private/contact messenger links
and all other Telegram and WhatsApp URLs remains in force.
31 December 2026, 1 and 2 January 2027: the exact public-channel posts /6, /9 and /10 may be cited.
"""

from html import unescape
from html.parser import HTMLParser

URL = "https://t.me/fatima_rustamova_pravo"
TITLE = "Фатима Рустамова | Судебная практика и право"
ATTRS = {"href": URL, "target": "_blank", "rel": "noopener noreferrer",
         "lang": "ru", "dir": "ltr"}
OPEN_TAG = f'<a href="{URL}" target="_blank" rel="noopener noreferrer" lang="ru" dir="ltr">'
LINK = OPEN_TAG + TITLE + "</a>"
CATALOGUES = {
    "publikatsii-i-nauchnye-raboty.html": ("Профессиональные площадки", "Публичный авторский канал Telegram"),
    "en/publikatsii-i-nauchnye-raboty.html": ("Professional platforms", "Public author channel on Telegram"),
    "zh/publikatsii-i-nauchnye-raboty.html": ("专业平台", "Telegram 公开作者频道"),
    "ar/publikatsii-i-nauchnye-raboty.html": ("المنصات المهنية", "القناة العامة للمؤلفة على Telegram"),
}


# An exact, independently verified public post. No wildcard or profile/contact expansion.
POST_URL = URL + "/6"
POST_ATTRS = {"href": POST_URL, "rel": "noopener noreferrer"}
POST_OPEN_TAG = f'<a href="{POST_URL}" rel="noopener noreferrer">'
POST_TITLE = "Гаражная амнистия: красные линии не всегда означают отказ"
POSTS = {POST_URL: POST_TITLE, URL + "/9": '30 лет работы в Таджикистане: почему российская пенсия не назначается автоматически', URL + "/10": 'Страховка не покрыла весь ремонт после ДТП. С кого требовать разницу?'}
POST_LABELS = {
    "publikatsii-i-nauchnye-raboty.html": "Открыть источник",
    "en/publikatsii-i-nauchnye-raboty.html": "Open source (Russian)",
    "zh/publikatsii-i-nauchnye-raboty.html": "打开俄语来源",
    "ar/publikatsii-i-nauchnye-raboty.html": "افتح المصدر (بالروسية)",
}


def approved_post(page, source, url=POST_URL):
    """Permit solely the exact post anchor in a genuine professional publication card."""
    if page not in CATALOGUES or url not in POSTS or source.count(url) != 1 or unescape(source).count(url) != 1:
        return False
    heading, label = CATALOGUES[page]
    prior = f'<section id="professional"><h2>{heading}</h2><p class="note">{label}: {LINK}.</p>'
    if source.count(prior) != 1:
        return False
    link = post_open_tag(url) + POST_LABELS[page] + "</a>"
    if source.count(link) != 1:
        return False
    parser = _EditorialPost(url)
    parser.feed(source)
    return parser.matches == 1


def post_open_tag(url):
    return f'<a href="{url}" rel="noopener noreferrer">'


class _EditorialPost(HTMLParser):
    def __init__(self, url):
        super().__init__(convert_charrefs=True)
        self.url = url
        self.sections = []
        self.items = []
        self.in_paragraph = False
        self.in_title = False
        self.title_parts = []
        self.title_verified = False
        self.matches = 0

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        raw = self.get_starttag_text()
        if tag == "section":
            if attr.get("id") == "platform-16":
                self.title_verified = False
                self.sections.append("platform-16" if raw == '<section class="card platform" id="platform-16">' and len(attrs) == len(attr) else None)
            else:
                self.sections.append("professional" if raw == '<section id="professional">' and len(attrs) == len(attr) else None)
        if tag == "li":
            self.title_verified = False
            self.in_title = False
            self.title_parts = []
            self.in_paragraph = False
            self.items.append(raw == '<li class="pubitem">' and len(attrs) == len(attr))
        if tag == "p":
            self.in_paragraph = raw == "<p>"
        if tag == "h4":
            self.in_title = (self.sections == ["professional", "platform-16"]
                             and self.items == [True] and raw == '<h4 lang="ru" dir="ltr">')
            self.title_parts = []
        if (tag == "a" and self.sections == ["professional", "platform-16"]
                and self.items == [True] and self.in_paragraph and self.title_verified
                and raw == post_open_tag(self.url) and attr == {"href": self.url, "rel": "noopener noreferrer"}
                and len(attrs) == len(attr)):
            self.matches += 1

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)

    def handle_endtag(self, tag):
        if tag == "h4":
            self.title_verified = self.in_title and "".join(self.title_parts) == POSTS[self.url]
            self.in_title = False
        if tag == "p":
            self.in_paragraph = False
        if tag == "li":
            if self.items:
                self.items.pop()
            self.title_verified = False
            self.in_title = False
            self.title_parts = []
            self.in_paragraph = False
        if tag == "section":
            if self.sections:
                self.sections.pop()
            self.in_paragraph = False


class _EditorialAnchor(HTMLParser):
    """Count the actual, exact anchor inside the professional note."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.sections = []
        self.note = False
        self.matches = 0

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag == "section":
            self.sections.append(attr.get("id"))
        if tag == "p":
            self.note = (self.sections and self.sections[-1] == "professional"
                         and self.get_starttag_text() == '<p class="note">')
        if (tag == "a" and self.note and self.get_starttag_text() == OPEN_TAG
                and len(attrs) == len(attr) and attr == ATTRS):
            self.matches += 1

    def handle_endtag(self, tag):
        if tag == "p":
            self.note = False
        if tag == "section" and self.sections:
            self.sections.pop()


def approved_note(page, source):
    """Return the exact neutral note only at the approved section position."""
    if page not in CATALOGUES:
        return None
    # Subtract only a structurally reviewed exact post; all other profile-prefix
    # appearances (including encoded copies and variants) still invalidate the note.
    checked = source
    for url in POSTS:
        if approved_post(page, source, url):
            checked = checked.replace(url, "", 1)
    if checked.count(URL) != 1 or unescape(checked).count(URL) != 1:
        return None
    heading, label = CATALOGUES[page]
    section = f'<section id="professional"><h2>{heading}</h2>'
    note = f'<p class="note">{label}: {LINK}.</p>'
    if source.count(section + note) != 1:
        return None
    parser = _EditorialAnchor()
    parser.feed(source)
    return note if parser.matches == 1 else None


def reviewed_editorial_telegram(page, source, tag, key, attrs, raw_tag, unique_attrs):
    if tag != "a" or key != "href" or not unique_attrs:
        return False
    if attrs == ATTRS and raw_tag == OPEN_TAG:
        return bool(approved_note(page, source))
    for url in POSTS:
        if attrs == {"href": url, "rel": "noopener noreferrer"} and raw_tag == post_open_tag(url):
            return approved_post(page, source, url)
    return False
