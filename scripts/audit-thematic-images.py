#!/usr/bin/env python3
"""Inventory real body imagery for every public sitemap page without fetching external services."""
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET
import argparse, json, re

ROOT=Path(__file__).resolve().parents[1]
LOCALES={"en","zh","ar"}
SERVICES={slug+".html" for slug in ("predstavitelstvo-v-sude-moskva","zemelnye-spory-yurist-moskva","semeynye-spory-yurist-moskva","nasledstvennye-spory-yurist-moskva","zhilishchnye-spory-yurist-moskva","arbitrazhnye-spory-yurist-moskva","pensionnye-spory-sfr-sud-moskva","voennye-spory-vyplaty-semyam-moskva","stoimost-sudebnogo-predstavitelstva-moskva")}
PERSONAL={"index.html": "fatima-white-suit-hero.avif", "pamyati-salamudina-rustamova.html": "salamudin-rustamov-portrait.webp", "manifest-printsipy-raboty-yurista.html": "fatima-white-suit-hero.avif"}
GENERIC=re.compile(r'(?:portrait|logo|favicon|hero[-_]handshake|avatar|flag|fatima[-_]|diplom)',re.I)

class BodyImages(HTMLParser):
    def __init__(self, data):
        super().__init__(convert_charrefs=True)
        self.depth=0; self.images=[]; self.inline=[]
        self.feed(data)
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag in {"main", "article"}: self.depth+=1
        if self.depth and tag=="img": self.images.append(a)
        if self.depth and tag=="svg" and a.get("role")=="img":
            self.inline.append(a)
    def handle_endtag(self, tag):
        if tag in {"main","article"}: self.depth=max(0,self.depth-1)

def categories(html,slug):
    if slug in SERVICES:return "service"
    if slug.startswith(("sud-mo-","sud-msk-")): return "court"
    if slug.startswith(("privacy-policy","analytics-consent")) or slug in {"robots.txt","sitemap.xml"}: return "technical"
    types=set()
    def walk(x):
        if isinstance(x,dict):
            t=x.get("@type")
            types.update(t if isinstance(t,list) else [t] if isinstance(t,str) else [])
            for v in x.values(): walk(v)
        elif isinstance(x,list):
            for v in x: walk(v)
    for block in re.findall(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',html,re.I|re.S):
        try: walk(json.loads(block))
        except (json.JSONDecodeError,TypeError): pass
    if types&{"Article","NewsArticle","BlogPosting"}:return "editorial"
    if "Service" in types or slug.endswith("stoimost-sudebnogo-predstavitelstva-moskva.html"):return "service"
    return "other"

def inventory(root=ROOT):
    sitemap=ET.parse(root/"sitemap.xml")
    checked=[]; problems=[]; absent=defaultdict(list)
    sitemap_urls=[node.text for node in sitemap.findall("./{*}url/{*}loc")]
    origin=urlsplit(sitemap_urls[0])
    extras=[f"{origin.scheme}://{origin.netloc}/{lang}/{slug}" for lang in sorted(LOCALES) for slug in ("privacy-policy.html","analytics-consent.html") if (root/lang/slug).is_file() and f"{origin.scheme}://{origin.netloc}/{lang}/{slug}" not in sitemap_urls]
    for url in sitemap_urls+extras:
        parts=urlsplit(url); rel=parts.path.lstrip("/")
        if not rel or rel.endswith("/"):rel+="index.html"
        bits=rel.split("/"); lang=bits[0] if bits[0] in LOCALES else "ru"
        slug=bits[-1]
        page=root/rel
        if not page.is_file():
            problems.append({"page":rel,"problem":"missing public file"}); continue
        html=page.read_text(encoding="utf-8")
        parser=BodyImages(html); category=categories(html,slug)
        genuine=False; graphic_count=0
        for img in parser.images:
            src=img.get("src","")
            if not img.get("alt","").strip(): problems.append({"page":rel,"problem":"missing alt","src":src})
            if not img.get("width") or not img.get("height"): problems.append({"page":rel,"problem":"missing intrinsic size","src":src})
            if not src:
                problems.append({"page":rel,"problem":"missing image src"}); continue
            asset=urlsplit(urljoin(url,src))
            if asset.hostname!=parts.hostname or asset.scheme!="https":
                problems.append({"page":rel,"problem":"external or non-HTTPS image; verify policy","src":src}); continue
            local=root/asset.path.lstrip("/")
            if not local.is_file():
                problems.append({"page":rel,"problem":"broken local image src","src":src}); continue
            graphic_count+=1
            if not GENERIC.search(local.name) or (category=="other" and PERSONAL.get(slug)==local.name):genuine=True
        if any(x.get("aria-label","").strip() or x.get("aria-labelledby","").strip() for x in parser.inline):
            genuine=True
        if not genuine:
            absent[category].append({"page":rel,"family":slug,"lang":lang,"body_images":len(parser.images),"inline_semantic_svg":len(parser.inline)})
        checked.append({"page":rel,"family":slug,"lang":lang,"category":category,"body_images":len(parser.images),"local_graphic_count":graphic_count,"thematic":genuine})
    return {"pages":len(checked),"sitemap_pages":len(sitemap_urls),"supplemental_pages":len(extras),"categories":dict(Counter(x["category"] for x in checked)),"missing":dict(absent),"technical_findings":problems}

def main():
    p=argparse.ArgumentParser();p.add_argument("--json",action="store_true");args=p.parse_args()
    report=inventory()
    if args.json: print(json.dumps(report,ensure_ascii=False,indent=2));return
    print(f"Public pages: {report['pages']} ({report['sitemap_pages']} sitemap + {report['supplemental_pages']} accessible supplementary pages); visual coverage by category:")
    for k,n in sorted(report["categories"].items()):
        rows=report["missing"].get(k,[])
        print(f"  {k}: {n-len(rows)}/{n} with detected thematic imagery; {len(rows)} require assessment")
        if k=="editorial":
            print("    missing editorial families:",", ".join(sorted({x["family"] for x in rows})))
    print("Technical findings:",len(report["technical_findings"]))
    for item in report["technical_findings"]: print(" ",item)
    # This scan reports deliberately minimal pages separately and does not substitute for human topic QA.
if __name__=="__main__":main()
