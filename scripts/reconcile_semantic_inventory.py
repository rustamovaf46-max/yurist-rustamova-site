#!/usr/bin/env python3
"""Read the preserved semantic map and merge a reviewed supplement."""
import argparse
import collections
import csv
import json
from urllib.parse import urldefrag
from xml.etree import ElementTree as ET
from build_semantic_inventory import BASE, COLUMNS, ROOT, language, normalize

REPORTS=ROOT/'reports'
BASELINE=REPORTS/'zeus-semantic-complete-2026-12-05.csv'
SUPPLEMENT=REPORTS/'zeus-semantic-supplement-2026-12-16.csv'

def read_rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))

def reconcile():
    locs=[e.text for e in ET.parse(ROOT/'sitemap.xml').getroot().findall('.//{*}url/{*}loc')]
    sitemap=set(locs)
    if len(locs)!=len(sitemap) or not all(url.startswith(BASE+'/') for url in sitemap):
        raise ValueError('Sitemap duplicates or foreign URLs')
    base=read_rows(BASELINE)
    extra=read_rows(SUPPLEMENT)
    mapped={}
    queries=set()
    for entry in base+extra:
        target=entry['Основная страница']
        url,_=urldefrag(target)
        lang=entry['Язык']
        key=(lang,normalize(entry['Запрос-кандидат']))
        if not key[1] or key in queries or lang!=language(url):
            raise ValueError(f'Empty, duplicated or wrong-language query: {key}')
        queries.add(key)
        mapped.setdefault(url,lang)
    if sitemap!=set(mapped):
        raise ValueError(f'Unmapped: {sorted(sitemap-set(mapped))}; invalid: {sorted(set(mapped)-sitemap)}')
    return base+extra, {
      'baseline_queries': len(base), 'supplement_queries':len(extra),
      'unique_language_query_pairs':len(queries), 'sitemap_urls':len(sitemap),
      'covered_canonical_urls':len(mapped),
      'fragment_targets':sum(bool(urldefrag(r['Основная страница']).fragment) for r in base+extra),
      'supplement_by_language':dict(sorted(collections.Counter(r['Язык'] for r in extra).items())),
      'limitation':'Editorial mapping only; no frequency data or search index guarantee.'}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=__import__('pathlib').Path)
    args=parser.parse_args()
    full, stats=reconcile()
    if args.out:
        with args.out.open('w',encoding='utf-8-sig',newline='') as stream:
            writer=csv.DictWriter(stream, fieldnames=COLUMNS,lineterminator='\n')
            writer.writeheader()
            writer.writerows(full)
    print(json.dumps(stats,ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()
