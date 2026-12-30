"""One owner-approved public author-channel citation, not a contact or ad link.

The 30 December 2026 instruction adds a new public channel to the publication
catalogue only; the existing prohibition on private/contact messenger links
and all other Telegram and WhatsApp URLs remains in force.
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
    if page not in CATALOGUES or source.count(URL) != 1 or unescape(source).count(URL) != 1:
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
    return (tag == "a" and key == "href" and attrs == ATTRS and unique_attrs
            and raw_tag == OPEN_TAG and bool(approved_note(page, source)))
