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
CATALOGUE_POST_2027_01_02 = CATALOGUE_CHANNEL + "/AaLVj9iYJm0"
CATALOGUE_POST_2027_01_02_TITLE = "Мошенники оформили кредит от вашего имени. Обязательно ли обращаться в суд по адресу банка?"
CATALOGUE_POST_TITLE = "Можно ли уменьшить цену муниципального контракта из-за налогового режима подрядчика?"
CATALOGUE_LABELS = {
    "publikatsii-i-nauchnye-raboty.html": ("Публичный канал автора", "Публикация подтверждена в кабинете; гостевой доступ не перепроверен", "Открыть источник"),
    "en/publikatsii-i-nauchnye-raboty.html": ("Public author channel", "Publication confirmed in the account; guest access not rechecked", "Open source (Russian)"),
    "zh/publikatsii-i-nauchnye-raboty.html": ("公开作者频道", "已在账户中确认发布；访客访问尚未复核", "打开俄语来源"),
    "ar/publikatsii-i-nauchnye-raboty.html": ("القناة العامة للمؤلفة", "تم تأكيد النشر في الحساب؛ لم تُراجع إتاحة الزوار", "افتح المصدر (بالروسية)"),
}
CATALOGUE_2027_01_02_LABELS = {
    "publikatsii-i-nauchnye-raboty.html": ("Публикация подтверждена в публичном канале; гостевой доступ не подтверждён", "<p>Тема: <span lang=\"ru\" dir=\"ltr\">Территориальная подсудность и спор о кредите, оформленном без согласия гражданина; определение ВС РФ № 5-КГ26-108-К2.</span></p>"),
    "en/publikatsii-i-nauchnye-raboty.html": ("Publication confirmed in the public channel; guest access not verified", "<p>Subject: <span lang=\"en\">Territorial jurisdiction in a dispute over a loan taken out without the citizen’s consent; Russian Supreme Court ruling No. 5-KG26-108-K2.</span></p>"),
    "zh/publikatsii-i-nauchnye-raboty.html": ("已确认在公开频道发布；尚未核实访客访问", "<p>主题: <span lang=\"zh\">未经公民同意办理的贷款争议及地域管辖；俄罗斯最高法院第5-КГ26-108-К2号裁定。</span></p>"),
    "ar/publikatsii-i-nauchnye-raboty.html": ("تم تأكيد النشر في القناة العامة؛ لم يُتحقق من إتاحة الوصول للزوار", "<p>الموضوع: <span lang=\"ar\">الاختصاص المكاني في نزاع بشأن قرض أُبرم دون موافقة المواطن؛ قرار المحكمة العليا الروسية رقم 5-КГ26-108-К2.</span></p>"),
}
CATALOGUE_REVIEWED_LINKS = (CATALOGUE_CHANNEL, CATALOGUE_POST, CATALOGUE_POST_2027_01_02)


def approved_catalogue_section(page_path):
    labels = CATALOGUE_LABELS.get(page_path)
    if not labels:
        return None
    channel_label, badge, post_label = labels
    new_badge, new_topic = CATALOGUE_2027_01_02_LABELS[page_path]
    return (
        '<section class="card platform" id="platform-17"><h3 lang="en">MAX</h3>'
        f'<p><a href="{CATALOGUE_CHANNEL}" rel="noopener noreferrer">{channel_label}</a></p>'
        '<ul class="publist"><li class="pubitem">'
        f'<p class="muted"><b>{new_badge}</b> · <span lang="en">MAX</span> · 2027-01-02</p>'
        f'<h4 lang="ru" dir="ltr">{CATALOGUE_POST_2027_01_02_TITLE}</h4>'
        + new_topic
        + f'<p><a href="{CATALOGUE_POST_2027_01_02}" rel="noopener noreferrer">{post_label}</a></p></li>'
        '<li class="pubitem">'
        f'<p class="muted"><b>{badge}</b> · <span lang="en">MAX</span> · 2027-01-01</p>'
        f'<h4 lang="ru" dir="ltr">{CATALOGUE_POST_TITLE}</h4>'
        f'<p><a href="{CATALOGUE_POST}" rel="noopener noreferrer">{post_label}</a></p></li></ul></section>'
    )


class _CatalogueAnchors(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.sections = []
        self.locations = {href: [] for href in CATALOGUE_REVIEWED_LINKS}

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
    if href not in CATALOGUE_REVIEWED_LINKS:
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
    if href in CATALOGUE_REVIEWED_LINKS:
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
