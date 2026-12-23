#!/usr/bin/env python3
"""Add the verified owner channels next to existing contact controls.

Usage: python3 scripts/install-contact-channels.py [--check]
Generated segments are stable and removable; only the owner phone/MAX are
placement anchors. Policy text and third-party contact links are not targets.
"""
import argparse
from collections import defaultdict
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
SITE = "xn--80aafwvmkbibjcl2m.xn--p1ai"
PHONE = "tel:+79099282398"
MAX = "https://max.ru/u/f9LHodD0cOJXOThelfL4zEZsDHL2apF2b_WxxjVt948nXhHX6XZt-opsspM"
BAR = {"mobile-bottom", "mobile-contact", "floating-contact"}
VOID = set("area base br col embed hr img input keygen link meta param source track wbr".split())
START = "<!-- Owner contact channels: start -->"
END = "<!-- Owner contact channels: end -->"
MANAGED = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
STYLE = '<link rel="stylesheet" href="assets/contact-channels.css">'
LABELS = {
    "ru": ("Другие способы связи", "Ещё", "Telegram-группа", "Эл. почта", "Telegram: написать", "WhatsApp"),
    "en": ("Other ways to contact us", "More", "Telegram group", "Email", "Message on Telegram", "WhatsApp"),
    "zh": ("其他联系方式", "更多", "Telegram 群组", "电子邮件", "Telegram 私信", "WhatsApp"),
    "ar": ("طرق تواصل أخرى", "المزيد", "مجموعة Telegram", "البريد الإلكتروني", "مراسلة عبر Telegram", "WhatsApp"),
}

def load_channels(root=ROOT):
    data = json.loads((root / "data/contact-channels.json").read_text(encoding="utf-8"))
    formats = {
        "telegram_group": r"https://t\.me/\+[A-Za-z0-9_-]+",
        "business_email": r"mailto:[A-Za-z0-9][A-Za-z0-9_.+%-]*@[A-Za-z0-9][A-Za-z0-9.-]*\.[A-Za-z]{2,}",
        "telegram_direct": r"https://t\.me/(?:[A-Za-z][A-Za-z0-9_]{3,31}|\+[1-9][0-9]{7,14})",
        "whatsapp": r"https://wa\.me/[1-9][0-9]{7,14}",
    }
    if not set(data) <= set(formats) or not {"telegram_group", "business_email"} <= set(data):
        raise ValueError("Configure the verified group/address and only recognized contact fields.")
    for key, value in data.items():
        if not isinstance(value, str) or not re.fullmatch(formats[key], value):
            raise ValueError(f"Unverified or invalid contact format: {key}")
    if data.get("telegram_direct") == data["telegram_group"]:
        raise ValueError("The public group cannot be used as a personal Telegram chat.")
    return data

class Source(HTMLParser):
    def __init__(self, value, is_policy):
        super().__init__(convert_charrefs=False)
        self.value = value
        self.newlines = [0] + [m.end() for m in re.finditer("\n", value)]
        self.open = []
        self.groups = {}
        self.hrefs = defaultdict(set)
        self.is_policy = is_policy
        self.head_end = None
        self.lang = "ru"
        self.feed(value)
        self.close()

    def pos(self):
        line, col = self.getpos()
        return self.newlines[line - 1] + col

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = (a.get("lang") or "ru").split("-")[0].lower()
        if tag in VOID:
            return
        if tag == "a" and self.open:
            parent = self.open[-1]
            self.hrefs[parent["start"]].add(a.get("href"))
            owner = a.get("href", "").strip() in {PHONE, MAX}
            in_policy_text = self.is_policy and any(x["tag"] == "main" for x in self.open)
            if owner and not in_policy_text:
                if parent["tag"] in {"body", "main", "html", "ul", "ol", "dl", "table", "tr"}:
                    raise ValueError("Unexpected owner link placement requiring manual review")
                placement = "bar" if parent["classes"] & BAR else "header" if "header-content" in parent["classes"] else "normal"
                self.groups.setdefault(parent["start"], {
                    "place": placement, "tag": parent["tag"], "last": None, "after_parent": None
                })
        self.open.append({"tag": tag, "start": self.pos(), "classes": set((a.get("class") or "").split()),
                          "href": a.get("href", "").strip()})

    def handle_startendtag(self, tag, attrs):
        if tag not in VOID:
            self.handle_starttag(tag, attrs)
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        start = self.pos()
        end = self.value.find(">", start) + 1
        if tag == "head":
            self.head_end = start
        for i in range(len(self.open) - 1, -1, -1):
            if self.open[i]["tag"] != tag:
                continue
            node = self.open[i]
            if tag == "a" and node["href"] in {PHONE, MAX} and i:
                group = self.groups.get(self.open[i-1]["start"])
                if group:
                    group["last"] = end
            group = self.groups.get(node["start"])
            if group:
                group["after_parent"] = end
            del self.open[i:]
            break

def menu(lang, place, channels, already, direct):
    full, short, tg, email, personal, wa = LABELS.get(lang, LABELS["ru"])
    arms = [("telegram_direct", personal), ("telegram_group", tg), ("whatsapp", wa), ("business_email", email)]
    links = []
    for key, label in arms:
        href = channels.get(key)
        if href and href not in already:
            rel = ' rel="noopener noreferrer"' if href.startswith("https:") else ""
            links.append(f'<li><a href="{escape(href, quote=True)}"{rel}>{escape(label)}</a></li>')
    if not links:
        return ""
    listing = '<ul class="contact-ways-links">' + "".join(links) + "</ul>"
    if direct:
        return f'<div class="contact-ways" data-contact-ways="direct" role="group" aria-label="{escape(full)}">{listing}</div>'
    summary = f'<summary><span class="contact-ways-long">{escape(full)}</span><span class="contact-ways-short">{escape(short)}</span></summary>'
    return f'<details class="contact-ways" data-contact-ways="{place}">{summary}{listing}</details>'

def transform(text, name, channels):
    base = MANAGED.sub("", text)
    if START in base or END in base:
        raise ValueError(f"Unpaired generated marker: {name}")
    file = Path(name).name
    src = Source(base, file == "privacy-policy.html")
    if not src.groups or src.head_end is None:
        raise ValueError(f"No approved editable contact block: {name}")
    prefix = "../" if Path(name).parent != Path(".") else ""
    style = STYLE.replace('href="', f'href="{prefix}')
    insert = {src.head_end: START + style + END}
    direct = file == "kontakty.html"
    for parent, group in src.groups.items():
        after = group["after_parent"] if group["tag"] == "p" else group["last"]
        if not after or after in insert:
            raise ValueError(f"Unexpected or ambiguous source insertion: {name}")
        block = menu(src.lang, group["place"], channels, src.hrefs[parent], direct)
        if block:
            insert[after] = START + block + END
    for at, piece in sorted(insert.items(), reverse=True):
        base = base[:at] + piece + base[at:]
    return base, len(insert) - 1

def site_pages(root=ROOT):
    nodes = ElementTree.parse(root / "sitemap.xml").getroot().findall(".//{*}loc")
    result = []
    for loc in nodes:
        url = urlsplit(loc.text)
        if url.scheme != "https" or url.hostname != SITE or url.query or url.fragment:
            raise ValueError("Unexpected sitemap URL")
        name = unquote(url.path).lstrip("/") or "index.html"
        if name in {"en/", "zh/", "ar/"}:
            name += "index.html"
        if not re.fullmatch(r"(?:(?:en|zh|ar)/)?[A-Za-z0-9-]+\.html", name):
            raise ValueError(f"Unexpected sitemap path: {name}")
        result.append(name)
    if len(result) != len(set(result)):
        raise ValueError("Duplicate sitemap path")
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    channels = load_channels()
    pages = site_pages()
    changed = {}
    blocks = 0
    for name in pages:
        public = ROOT / name
        original = public.read_text(encoding="utf-8")
        new, count = transform(original, name, channels)
        if new != original:
            changed[public] = new
        blocks += count
    if not args.check:
        for path, data in changed.items():
            path.write_text(data, encoding="utf-8")
    print(f"Contact groups: {blocks}; sitemap pages: {len(pages)}; {'require regeneration' if args.check else 'updated'}: {len(changed)}")
    if args.check and changed:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
