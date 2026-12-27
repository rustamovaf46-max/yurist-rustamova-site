#!/usr/bin/env python3
"""Read-only, category-aware source, metadata and link inventory. No HTTP claims."""
import argparse, importlib.util, json, re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET
from seo_audit import ROOT, SITE, HOST, Scan, local_name, UTILITY_NO_INDEX
from build_semantic_inventory import normalize

LOCALES = {"en", "ar", "zh"}
# These are author / event / project news, not legal analysis; still audited for metadata.
NONLEGAL_EDITORIAL = {
    "zevs-avtonomnyy-ii-upravlyayushchiy-biznesom.html",
    "diplom-pro-bono-300-pravovaya-opora-2026.html",
    "konferentsiya-budushchee-sudebnogo-predstavitelya-21-dekabrya-2026.html",
    "konferentsiya-21-dekabrya-rassylka-zavershena.html",
    "konferentsiya-21-dekabrya-pryamoy-efir.html",
    "konferentsiya-sudebnoe-predstavitelstvo-vystupleniya.html",
    "edinstvo-rossiyskoy-zashchity-video.html",
}
OFFICIAL_DOMAINS = {"vsrf.ru", "ksrf.ru", "pravo.gov.ru", "government.ru", "sfr.gov.ru", "minjust.gov.ru", "epp.genproc.gov.ru", "sudrf.ru", "arbitr.ru", "mos-gorsud.ru", "rosreestr.gov.ru", "nalog.gov.ru", "ombudsmanbiz.ru", "fparf.ru"}
JSON_LD = re.compile(r'<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', re.I | re.S)

def official_specific(url):
    p = urlsplit(url)
    domain = p.hostname or ""
    if not any(domain == d or domain.endswith("." + d) for d in OFFICIAL_DOMAINS):
        return False
    return (p.path.strip("/") != "" or bool(p.query)) and p.scheme in {"https", "http"}

def report(root=ROOT):
    spec = importlib.util.spec_from_file_location("thematic_categories", root / "scripts/audit-thematic-images.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    urls = [e.text for e in ET.parse(root / "sitemap.xml").getroot().findall(".//{*}url/{*}loc")]
    urls += [urljoin(SITE, p) for p in sorted(UTILITY_NO_INDEX) if (root / p).is_file()]
    fields = {"title": defaultdict(list), "description": defaultdict(list)}
    external = defaultdict(set)
    legal_review, legal_specific, empty_desc, invalid_jsonld, tags, pages = [], [], [], [], [], []
    for u in urls:
        rel = local_name(u)
        if rel is None or not (root / rel).is_file():
            raise ValueError(f"Missing invalid page: {u}")
        raw = (root / rel).read_text(encoding="utf-8")
        parser = Scan(); parser.feed(raw)
        parts = rel.split("/"); lang = parts[0] if parts[0] in LOCALES else "ru"
        slug = parts[-1]; cat = mod.categories(raw,slug)
        pages.append({"page":rel,"lang":lang,"category":cat})
        # Legal noindex disclosures are not targets for indexed search snippets.
        if rel not in UTILITY_NO_INDEX:
            for field, value in [("title","".join(parser.title_text)),("description",parser.description)]:
                if value.strip():
                    fields[field][(lang,normalize(value))].append(rel)
                elif field=="description": empty_desc.append(rel)
        for block in JSON_LD.findall(raw):
            try: json.loads(block)
            except (TypeError, ValueError): invalid_jsonld.append(rel)
        if re.search(r'<meta\b[^>]*name=["\']keywords["\']',raw,re.I): tags.append(rel)
        links = set()
        for href in parser.links:
            target = urljoin(u,href); pp=urlsplit(target)
            if pp.scheme in {"http","https"} and pp.hostname and pp.hostname != HOST:
                links.add(target); external[target].add(rel)
        if cat == "editorial" and slug not in NONLEGAL_EDITORIAL:
            specific = sorted(t for t in links if official_specific(t))
            if specific: legal_specific.append({"page":rel,"candidate_urls":specific})
            else: legal_review.append({"page":rel,"external_candidates":sorted(links)})
    return {"pages":len(pages), "duplicate_normalized_metadata":{
        key:[{"lang":lang,"pages":values} for (lang,_), values in sorted(mapping.items()) if len(values)>1]
        for key,mapping in fields.items()},
        "empty_indexed_descriptions":empty_desc, "invalid_jsonld":sorted(set(invalid_jsonld)),
        "pages_with_meta_keywords":tags,
        "legal_editorial_pages_with_official_specific_link_candidates":legal_specific,
        "legal_editorial_pages_for_primary_source_review":legal_review,
        "external_links":[{"url":u,"pages":sorted(uses)} for u,uses in sorted(external.items())],
        "note":"Local source inventory only. A specific official path is a candidate, not confirmation of the cited act. Meta keywords are optional; do not stuff them. External links require independent bounded live verification."}

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path);args=p.parse_args()
    result=report()
    if args.out:
        args.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:len(v) if isinstance(v,list) else {j:len(x) for j,x in v.items()} if k=="duplicate_normalized_metadata" else v for k,v in result.items() if k!="note"},ensure_ascii=False,indent=2))
    raise SystemExit(1 if result["invalid_jsonld"] else 0)
