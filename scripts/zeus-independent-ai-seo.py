#!/usr/bin/env python3
"""Local read-only SEO evidence check of PUBLIC repo pages.

External model calls are disabled pending a reviewed Russian processing route.
No source/site mutations, client documents, credentials, or network calls.
"""
import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = [
    "index.html",
    "predstavitelstvo-v-sude-moskva.html",
    "zemelnye-spory-yurist-moskva.html",
    "semeynye-spory-yurist-moskva.html",
    "nasledstvennye-spory-yurist-moskva.html",
    "zhilishchnye-spory-yurist-moskva.html",
    "arbitrazhnye-spory-yurist-moskva.html",
    "pensionnye-spory-sfr-sud-moskva.html",
    "voennye-spory-vyplaty-semyam-moskva.html",
    "sudebnyy-yurist-goroda-moskovskoy-oblasti.html",
    "sudebnyy-yurist-moskva-stantsii-metro.html",
]
SYSTEM = (
    "Ты независимый технический SEO-аналитик русскоязычного юридического сайта. "
    "Критически оцени только предоставленный публичный HTML. "
    "Не утверждай, что посетил живой сайт, получил доступ к поисковой выдаче, "
    "Google Search Console или Яндекс Вебмастеру, если это не так. "
    "Разделяй проверенные факты и гипотезы, выделяй риск дорвеев, "
    "качество юридических материалов, тематическую перелинковку, структуру услуг, "
    "доступность и оригинальность. Найди максимум десять приоритетных исправлений "
    "с точными ссылками и объяснениями. Не гарантируй индексацию и лиды. "
    "Запрещено цитировать или домысливать закрытые дела и персональные данные клиентов."
)

class Extract(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ignored = 0
        self.text = []
        self.links = []
    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        if tag in {"script", "style", "noscript"}:
            self.ignored += 1
        if tag == "a" and props.get("href"):
            self.links.append(props["href"])
    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript"} and self.ignored:
            self.ignored -= 1
    def handle_data(self, data):
        if not self.ignored and data.strip():
            self.text.append(" ".join(data.split()))

def evidence():
    blocks = []
    for name in PAGES:
        raw = (ROOT / name).read_text("utf-8")
        p = Extract()
        p.feed(raw)
        meaningful = " ".join(p.text)[:2300]
        title = re.search(r"<title>([^<]+)</title>", raw, re.I)
        desc = re.search(r'<meta\s+name="description"\s+content="([^"]+)"', raw, re.I)
        internal = sorted({a for a in p.links if a.startswith("/") and a.endswith(".html")})
        blocks.append(json.dumps({
            "page": "https://юриструстамова.рф/" + ("" if name == "index.html" else name),
            "title": title.group(1) if title else "",
            "description": desc.group(1) if desc else "",
            "text_sample": meaningful,
            "internal_links": internal[:30],
        }, ensure_ascii=False))
    return SYSTEM + "\n\nПроверяемые публичные материалы из GitHub, не живой сайт:\n" + "\n".join(blocks)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--provider", choices=["gemini", "alice", "both", "dry-run"], default="dry-run")
    p.add_argument("--approved", choices=["no", "yes"], default="no")
    args = p.parse_args()
    if args.provider != "dry-run":
        print("LIVE API DISABLED: внешние модели отключены; доступна локальная проверка dry-run.", file=sys.stderr)
        return 2
    prompt = evidence()
    print("Проверено исходных публичных страниц:", len(PAGES))
    print("Длина запроса (символов):", len(prompt))
    print("DRY RUN: внешние API НЕ ВЫЗВАНЫ, расходов нет.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
