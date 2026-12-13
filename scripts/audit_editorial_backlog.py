#!/usr/bin/env python3
"""Git-history based editorial production ledger (source only, not live verification).

Counts actual newly added article files and *candidate* substantial rewrites.
Translation presence and rough coverage are separate, never substitutes for
linguistic/legal editorial review. Used by the two daily ZEUS automations.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, date, timedelta
from difflib import SequenceMatcher
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
from zoneinfo import ZoneInfo
from xml.etree import ElementTree as ET
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
MOSCOW = ZoneInfo("Europe/Moscow")
NEW_START = date(2026, 10, 18)
REWRITE_START = date(2026, 11, 12)
LANGUAGES = ("en", "zh", "ar")

class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.article_urls = []
    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "a" and "legal-article" in d.get("class", "").split():
            self.article_urls.append(d.get("href", ""))

class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.suppress = 0
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self.suppress += 1
    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self.suppress:
            self.suppress -= 1
    def handle_data(self, data):
        if not self.suppress:
            self.parts.append(data)
    def get(self):
        return " ".join(" ".join(self.parts).split())

def article_html(html):
    m = re.search(r"<article\b[^>]*>(.*?)</article>", html, re.I | re.S)
    if m: return m.group(1)
    m = re.search(r"<main\b[^>]*>(.*?)</main>", html, re.I | re.S)
    return m.group(1) if m else html

def visible(html):
    t = Text()
    t.feed(article_html(html))
    return t.get()

def git(*args):
    p = subprocess.run(["git", *args], cwd=ROOT, text=True, capture_output=True)
    return p.stdout if p.returncode == 0 else ""

def require_complete_history():
    state = git("rev-parse", "--is-shallow-repository").strip()
    if state != "false":
        raise RuntimeError(
            "Cannot count editorial dates without complete Git history. "
            "Use checkout fetch-depth: 0 or run git fetch --unshallow."
        )

def when(s):
    try:
        return datetime.fromisoformat(s.strip()).astimezone(MOSCOW).date()
    except ValueError:
        return None

def source_added_on(path):
    history = git("log", "--diff-filter=A", "--format=%cI", "--", path).splitlines()
    if not history:
        history = git("log", "--reverse", "--format=%cI", "--", path).splitlines()
        return when(history[0]) if history else None
    return when(history[-1])

def substantial(old, new):
    # Exclude non-editorial modifications to analytics, metadata, scripts and dates.
    a, b = visible(old).split(), visible(new).split()
    if len(a) < 120 or len(b) < 120:
        return False
    sm = SequenceMatcher(None, a, b, autojunk=True)
    added = sum(j2 - j1 for op, _, _, j1, j2 in sm.get_opcodes() if op in ("insert", "replace"))
    return added >= 100 and added / max(len(b), 1) >= .07

def rewrite_days(path, since):
    history = git("log", "--since=" + since.isoformat() + "T00:00:00+03:00",
                  "--format=%H|%cI", "--", path).splitlines()
    days = set()
    for entry in history:
        if "|" not in entry: continue
        sha, stamp = entry.split("|", 1)
        day = when(stamp)
        if day is None or day < since: continue
        newer = git("show", sha + ":" + path)
        older = git("show", sha + "^:" + path)
        if newer and older and substantial(older, newer):
            days.add(day.isoformat())
    return sorted(days)

def collect(today):
    require_complete_history()
    a = Anchors()
    for catalog in ("sudebnaya-praktika-i-obraztsy.html", "praktika-vs-i-ks.html"):
        a.feed((ROOT / catalog).read_text(encoding="utf-8"))
    listed = [urlparse(u).path.lstrip("/") for u in a.article_urls]
    names = sorted(set(p for p in listed if p.endswith(".html") and "/" not in p))
    indexed = {urlparse(x.text.strip()).path.lstrip("/") for x in
               ET.parse(ROOT / "sitemap.xml").getroot().iter()
               if x.tag.endswith("loc") and x.text}
    invalid, sources, new_credits, rewrites, incomplete = [], [], [], [], []
    for path in names:
        source = ROOT / path
        if not source.is_file() or path not in indexed:
            invalid.append(path); continue
        ru = source.read_text(encoding="utf-8")
        introduced = source_added_on(path)
        # This is the first source commit, not necessarily first HTTP 200 on REG.RU.
        if introduced and NEW_START <= introduced <= today:
            new_credits.append({"date": introduced.isoformat(), "path": path})
        if introduced:
            for d in rewrite_days(path, REWRITE_START):
                # A substantial edit on the publication day is part of the new
                # issue, not a second credit for rewriting an existing article.
                if introduced.isoformat() < d <= today.isoformat():
                    rewrites.append({"date": d, "path": path})
        base_body = article_html(ru)
        ru_chars = len(visible(ru))
        ru_headings = len(re.findall(r"<h[23]\b", base_body, re.I))
        status = {}
        for lang in LANGUAGES:
            relative = f"{lang}/{path}"
            file = ROOT / relative
            if not file.exists() or relative not in indexed:
                status[lang] = "missing"
            else:
                foreign = file.read_text(encoding="utf-8")
                ratio = len(visible(foreign)) / max(ru_chars, 1)
                headings = len(re.findall(r"<h[23]\b", article_html(foreign), re.I))
                min_ratio = {"en": .45, "zh": .20, "ar": .35}[lang]
                # Presence ≠ completeness. Red flags are only heuristic.
                status[lang] = ("review_abbreviated" if ratio < min_ratio or
                                headings < max(1, round(ru_headings * .5))
                                else "present_unverified")
        if any(value != "present_unverified" for value in status.values()):
            incomplete.append({"path": path, "translations": status})
        sources.append({"path": path, "introduced": introduced.isoformat() if introduced else None})
    days_new = (today - NEW_START).days + 1
    days_rewrite = (today - REWRITE_START).days + 1
    legacy = {row["path"] for row in sources if row["introduced"]
              and row["introduced"] <= "2026-11-11"}
    rewritten_legacy = {row["path"] for row in rewrites if row["path"] in legacy}
    summary = {
        "as_of_moscow": today.isoformat(),
        "scope": "articles linked from the judicial library; GitHub commits only",
        "catalog_unique_articles": len(names), "catalog_duplicate_links": len(listed) - len(names),
        "invalid_source_or_sitemap": invalid,
        "new_articles_start": NEW_START.isoformat(), "new_articles_expected": days_new,
        "new_articles_confirmed_in_git": len(new_credits),
        "new_articles_source_deficit": max(0, days_new - len(new_credits)),
        "new_article_missing_calendar_days": sorted(
            (NEW_START + timedelta(days=k)).isoformat() for k in range(days_new)
            if (NEW_START + timedelta(days=k)).isoformat() not in {x["date"] for x in new_credits}
        ),
        "rewrites_start": REWRITE_START.isoformat(), "rewrites_expected": days_rewrite,
        "substantial_rewrite_candidates_in_git": len(rewrites),
        "original_library_articles": len(legacy),
        "original_articles_rewritten_candidates": len(rewritten_legacy),
        "original_articles_not_yet_rewritten": sorted(legacy - rewritten_legacy),
        # Archive coverage is a fixed set of pages; the daily production
        # obligation continues after all those pages have been rewritten.
        # rewrite_days() gives at most one candidate for each path/date.
        "rewrite_source_deficit_lower_bound": max(0, days_rewrite - len(rewrites)),
        "rewrite_absent_calendar_days": sorted(
            (REWRITE_START + timedelta(days=k)).isoformat() for k in range(days_rewrite)
            if (REWRITE_START + timedelta(days=k)).isoformat() not in {x["date"] for x in rewrites}
        ),
        "translation_sets_missing_or_abbreviated_by_heuristic": incomplete,
        "new_credits": new_credits,
        "rewrite_candidates": rewrites,
        "article_introduction_dates": sources,
        "limits": [
            "Counts are GitHub-source credits, not proof of actual live publication.",
            "Substantial rewrites require legal/editorial review; the candidate count is not guaranteed.",
            "A translated file is not proof of complete or accurate translation.",
            "All publication dates must reflect actual first live appearance, not backdated debts.",
            "GitHub Actions lack authorized REG.RU write access: check live separately.",
        ],
    }
    return summary

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="editorial-backlog.json")
    args = p.parse_args()
    today = datetime.now(MOSCOW).date()
    try:
        report = collect(today)
    except RuntimeError as error:
        p.exit(2, f"{error}\n")
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8")
    concise = {k:v for k,v in report.items() if k not in
               ("article_introduction_dates", "new_credits", "rewrite_candidates")}
    print(json.dumps(concise, ensure_ascii=False, indent=2))
    if report["invalid_source_or_sitemap"]:
        raise SystemExit("ERROR: missing article files or sitemap entries")
