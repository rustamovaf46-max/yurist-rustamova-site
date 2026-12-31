"""One reviewed informational community link in the publication catalogues.

All direct-contact, private group, alternate and promotional messenger links
remain outside this narrow exception.
"""
from html import unescape
from html.parser import HTMLParser
from scripts.editorial_telegram import CATALOGUES, approved_note as approved_telegram_note

URL = 'https://chat.whatsapp.com/BuCWlbvLdpAERPbh4g4Cj3'
LABELS = {'publikatsii-i-nauchnye-raboty.html':'Сообщество WhatsApp','en/publikatsii-i-nauchnye-raboty.html':'WhatsApp community','zh/publikatsii-i-nauchnye-raboty.html':'WhatsApp 社区','ar/publikatsii-i-nauchnye-raboty.html':'مجتمع WhatsApp'}
DETAILS = {
    "publikatsii-i-nauchnye-raboty.html": "Сообщество «Рустамова Фатима»: вход по приглашению. Объявления и материалы доступны участникам сообщества; отдельные ссылки на публикации не указаны.",
    "en/publikatsii-i-nauchnye-raboty.html": "The Rustamova Fatima community: access by invitation. Announcements and materials are available to community members; individual post links are not listed.",
    "zh/publikatsii-i-nauchnye-raboty.html": "“鲁斯塔莫娃·法蒂玛”社区：通过邀请加入。公告和资料面向社区成员；此处不列出单篇帖文链接。",
    "ar/publikatsii-i-nauchnye-raboty.html": "مجتمع «رستاموفا فاطمة»: الانضمام بالدعوة. الإعلانات والمواد متاحة لأعضاء المجتمع؛ ولا تُدرج هنا روابط المنشورات الفردية.",
}
ATTRS = {'href':URL,'target':'_blank','rel':'noopener noreferrer'}
OPEN_TAG = f'<a href="{URL}" target="_blank" rel="noopener noreferrer">'

def note_for(page):
    return f'<p class="note">{OPEN_TAG}{LABELS[page]}</a>.</p>'

def card_for(page):
    return ('<section class="card platform" id="platform-18"><h3 lang="en">WhatsApp</h3>'
            +note_for(page)+f'<p class="note">{DETAILS[page]}</p></section>')

class _EditorialAnchor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.sections=[]; self.note=False; self.matches=0
    def handle_starttag(self, tag, attrs):
        attr=dict(attrs)
        if tag=='section': self.sections.append(attr.get('id'))
        if tag=='p': self.note=bool(self.sections[-2:]==['professional','platform-18'] and self.get_starttag_text()=='<p class="note">')
        if tag=='a' and self.note and self.get_starttag_text()==OPEN_TAG and len(attrs)==len(attr) and attr==ATTRS: self.matches+=1
    def handle_endtag(self, tag):
        if tag=='p': self.note=False
        if tag=='section' and self.sections:
            self.sections.pop(); self.note=False

def approved_whatsapp_note(page, source):
    if page not in LABELS or source.count(URL)!=1 or unescape(source).count(URL)!=1: return None
    prior=approved_telegram_note(page,source)
    if not prior: return None
    heading,_=CATALOGUES[page]
    note=note_for(page)
    anchor=f'<section id="professional"><h2>{heading}</h2>'+prior
    if source.count(anchor)!=1 or source.count(card_for(page))!=1: return None
    parser=_EditorialAnchor(); parser.feed(source); parser.close()
    return note if parser.matches==1 else None

def reviewed_editorial_whatsapp(page, source, tag, key, attrs, raw_tag, unique_attrs):
    return tag=='a' and key=='href' and attrs==ATTRS and unique_attrs and raw_tag==OPEN_TAG and bool(approved_whatsapp_note(page,source))
