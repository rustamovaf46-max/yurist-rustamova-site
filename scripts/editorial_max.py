"""Exact reviewed editorial MAX links, never approved contact destinations."""
import re
from html.parser import HTMLParser
from urllib.parse import urlparse

PAGE = "o-yuriste-fatima-rustamova.html"
URL = "https://max.ru/roskvartal/AaJk-1DFNXY"
LINK = f'<a href="{URL}" rel="noopener noreferrer">MAX — анонс РосКвартала</a>'
SCOPE = 'id="publikatsii-i-issledovaniya"'
CARD = '<article id="roskvartal-publication" aria-labelledby="roskvartal-title">'


CATALOGUE_CHANNEL = "https://max.ru/channel_fatima_rustamova_pravo"
CATALOGUE_POST = CATALOGUE_CHANNEL + "/AaLOAp39MV0"
CATALOGUE_POST_TITLE = "Можно ли уменьшить цену муниципального контракта из-за налогового режима подрядчика?"
CATALOGUE_LABELS = {
    "publikatsii-i-nauchnye-raboty.html": ("Публичный канал автора", "Публикация подтверждена в кабинете; гостевой доступ не перепроверен", "Открыть источник"),
    "en/publikatsii-i-nauchnye-raboty.html": ("Public author channel", "Publication confirmed in the account; guest access not rechecked", "Open source (Russian)"),
    "zh/publikatsii-i-nauchnye-raboty.html": ("公开作者频道", "已在账户中确认发布；访客访问尚未复核", "打开俄语来源"),
    "ar/publikatsii-i-nauchnye-raboty.html": ("القناة العامة للمؤلفة", "تم تأكيد النشر في الحساب؛ لم تُراجع إتاحة الزوار", "افتح المصدر (بالروسية)"),
}


def approved_catalogue_section(page_path):
    labels = CATALOGUE_LABELS.get(page_path)
    if not labels:
        return None
    channel_label, badge, post_label = labels
    return (
        '<section class="card platform" id="platform-17"><h3 lang="en">MAX</h3>'
        f'<p><a href="{CATALOGUE_CHANNEL}" rel="noopener noreferrer">{channel_label}</a></p>'
        '<ul class="publist"><li class="pubitem">'
        f'<p class="muted"><b>{badge}</b> · <span lang="en">MAX</span> · 2027-01-01</p>'
        f'<h4 lang="ru" dir="ltr">{CATALOGUE_POST_TITLE}</h4>'
        f'<p><a href="{CATALOGUE_POST}" rel="noopener noreferrer">{post_label}</a></p></li></ul></section>'
    )


class _CatalogueAnchors(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.sections = []
        self.locations = {CATALOGUE_CHANNEL: [], CATALOGUE_POST: []}

    def handle_starttag(self, tag, attrs):
        if tag == "section":
            self.sections.append(dict(attrs).get("id"))
        if tag == "a":
            for key, value in attrs:
                if key == "href" and value in self.locations:
                    self.locations[value].append(tuple(self.sections))

    def handle_endtag(self, tag):
        if tag == "section" and self.sections:
            self.sections.pop()


def _reviewed_catalogue_max(page_path, source, href):
    if href not in (CATALOGUE_CHANNEL, CATALOGUE_POST):
        return False
    section = approved_catalogue_section(page_path)
    if not section or source.count(section) != 1:
        return False
    anchors = _CatalogueAnchors()
    anchors.feed(source)
    anchors.close()
    return all(
        len(locations) == 1 and locations[0][-2:] == ("professional", "platform-17")
        for locations in anchors.locations.values()
    )


def reviewed_editorial_max(page_path, source, href):
    if href in (CATALOGUE_CHANNEL, CATALOGUE_POST):
        return _reviewed_catalogue_max(page_path, source, href)
    if page_path != PAGE or href != URL or source.count(URL) != 1:
        return False
    section = re.search(r'<section ' + re.escape(SCOPE) + r'[^>]*>((?:(?!</section>).)*)</section>', source, re.S)
    if not section:
        return False
    card = re.search(re.escape(CARD) + r'((?:(?!</article>).)*)</article>', section[1], re.S)
    return bool(card and LINK in card[1])


def max_destination(href):
    return urlparse(href).hostname in ("max.ru", "www.max.ru")


def owner_max_count(page_path, source, hrefs, owner_href):
    """Count only owner links; reject non-owner MAX except the reviewed editorial anchor."""
    owner_count = 0
    for href in hrefs:
        if not max_destination(href):
            continue
        if href == owner_href:
            owner_count += 1
        elif not reviewed_editorial_max(page_path, source, href):
            raise ValueError(f"{page_path}: unapproved MAX destination: {href}")
    return owner_count
