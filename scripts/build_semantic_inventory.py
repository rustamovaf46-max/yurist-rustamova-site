#!/usr/bin/env python3
"""Build/check the editorial search-intent map against the production sitemap."""
import argparse
import collections
import csv
import json
import re
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://xn--80aafwvmkbibjcl2m.xn--p1ai'
DATE = '2026-12-05'
BASE_COLUMNS = ('Запрос-кандидат', 'Язык', 'География', 'Намерение', 'Группа', 'Приоритет', 'Основная страница', 'Основание', 'Резервная страница')
COLUMNS = (*BASE_COLUMNS, 'Проверка спроса', 'Группа охвата')
langs = {'en', 'zh', 'ar'}

def normalize(query):
    query = unicodedata.normalize("NFKC", query).casefold().replace('ё','е')
    return ' '.join(re.findall(r'[^\W_]+', query, re.UNICODE))

def language(url):
    first = urlparse(url).path.split('/')[1]
    return first if first in langs else 'ru'

def row(q, lang, geo, intent, cluster, p, url, src, state='Редакционный кандидат; частотность этой фразы отдельно не подтверждена'):
    return dict(zip(COLUMNS, (q,lang,geo,intent,cluster,p,url,src,'',state,'')))

utility = {
    'privacy-policy.html': ('Фатима Рустамова политика обработки персональных данных','юриструстамова.рф политика конфиденциальности'),
    'analytics-consent.html': ('Фатима Рустамова согласие на веб аналитику','юриструстамова.рф согласие на метрику и вебвизор'),
}
ru = [
    ('registratsiya-doma-posle-istecheniya-arendy-uchastka.html','Оспорить приостановление Росреестра после окончания аренды участка','Регистрация дома, завершённого в период аренды участка','P2','регистрация дома после окончания аренды земли','Росреестр приостановил регистрацию дома после аренды'),
    ('diplom-pro-bono-300-pravovaya-opora-2026.html','Навигация по сведениям об авторе','Награда PRO Bono 300','P3','Фатима Рустамова диплом про боно 300 правовая опора','PRO Bono 300 правовая опора Рустамова 2026'),
    ('mirovye-sudi-moskvy-i-moskovskoy-oblasti.html','Найти виды и адреса судебных участков','Справочник мировых судей','P3','мировые судьи москвы и московской области судебные участки','официальный список участков мировых судей москва и область'),
    ('sudebnaya-praktika-i-obraztsy.html','Найти подборку практики и образцов','Библиотека правовых разборов','P2','судебная практика и образцы документов фатима рустамова','библиотека судебной практики с образцами исков и жалоб'),
    ('sudy-moskvy-i-moskovskoy-oblasti.html','Найти суд и его юрисдикцию','Справочник судов общей юрисдикции и арбитража','P3','суды москвы и московской области адреса и подсудность','официальные сайты судов москвы и московской области справочник'),
    *[(slug,'Найти официальный документ сайта','Документы сайта','Служебное',*queries) for slug,queries in utility.items()]
]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=ROOT)
    parser.add_argument('--signal-sitemap', type=Path, help='Use verified sitemap file instead of checkout sitemap.xml')
    parser.add_argument('--out', type=Path, default=ROOT/'reports'/f'zeus-semantic-complete-{DATE}.csv')
    parser.add_argument('--validation', type=Path)
    a=parser.parse_args()
    base_file=a.repo/'reports'/f'zeus-semantic-core-msk-mo-{DATE}.csv'
    data_file=ROOT/'reports'/f'zeus-semantic-additions-{DATE}.tsv'
    root=ET.parse(a.signal_sitemap or a.repo/'sitemap.xml').getroot()
    locs=[node.text for node in root.findall('.//{*}url/{*}loc')]
    sitemap=set(locs)
    if len(locs)!=len(sitemap): raise SystemExit('duplicate sitemap URL')
    if not all(urlparse(u).netloc == urlparse(BASE).netloc and urlparse(u).scheme == 'https' and not(urlparse(u).query or urlparse(u).fragment) for u in sitemap):
        raise SystemExit('sitemap contains a noncanonical-origin URL, query, or fragment')
    with base_file.open(encoding='utf-8-sig',newline='') as f:
        baseline=list(csv.DictReader(f))
    rows=[]
    for old in baseline:
        old['Проверка спроса']='Редакционный кандидат; см. отдельный лист измерений, не переносить цифры на варианты'
        old['Группа охвата']=''
        rows.append(old)
    for slug,intent,cluster,p,*queries in ru:
        url=BASE+'/'+slug
        if slug in utility and url not in sitemap: continue
        for q in queries: rows.append(row(q,'ru','Москва / МО' if p=='P3' and 'суд' in cluster.lower() else 'Россия',intent,cluster,p,url,'Редакционная фраза по назначению страницы','Навигация без измерения спроса' if p=='Служебное' else 'Редакционный кандидат; частотность не измерена'))
    with data_file.open(encoding='utf-8',newline='') as f:
        added=list(csv.DictReader(f,delimiter='\t'))
    for item in added:
        slug=item['slug']
        rurl=BASE+'/'+slug+'.html'
        if rurl not in sitemap: raise SystemExit('missing RU source in map: '+rurl)
        for lang in ('en','zh','ar'):
            url=BASE+'/'+lang+'/'+slug+'.html'
            if url not in sitemap: raise SystemExit('missing matching variant '+url)
            for key in ('primary','variant'):
                navigation=slug in ('pamyati-salamudina-rustamova','diplom-pro-bono-300-pravovaya-opora-2026')
                city=slug=='stoimost-sudebnogo-predstavitelstva-moskva'
                rows.append(row(item[lang+'_'+key],lang,'Москва / МО' if city else 'Российское право или бренд; без зарубежной геопривязки',item['intent'],item['intent'],'P1' if city else 'P3',url,'Редакционная локализация по фактическому содержанию той же языковой страницы','Частотность не измерена; НЕ переводить российские показатели' if not navigation else 'Неизмеренный именной запрос'))
    evidence_path=ROOT/'reports'/f'zeus-semantic-wordstat-evidence-{DATE}.tsv'
    with evidence_path.open(encoding='utf-8',newline='') as f:
        evidence=list(csv.DictReader(f,delimiter='\t'))
    measured={}
    for x in evidence:
        key=normalize(x['Запрос'])
        target=BASE+x['Основная страница']
        if key in measured and measured[key]['Основная страница']!=x['Основная страница']:
            raise SystemExit('conflicting evidence targets: '+key)
        if target not in sitemap or not x['Показатель'].isdigit():
            raise SystemExit('invalid evidence row: '+str(x))
        measured.setdefault(key,x)
    old_by_key={(r['Язык'],normalize(r['Запрос-кандидат'])):r for r in rows}
    for key,x in measured.items():
        target=BASE+x['Основная страница']
        status='Измеренная исходная формулировка; срезы и методика в отдельном листе Вордстат'
        if ('ru',key) in old_by_key:
            prior=old_by_key[('ru',key)]
            if prior['Основная страница']!=target: raise SystemExit('measured query points to competing page: '+key)
            prior['Проверка спроса']=status
        else:
            commercial='yurist-moskva.html' in target or target.endswith(('predstavitelstvo-v-sude-moskva.html','pensionnye-spory-sfr-sud-moskva.html','voennye-spory-vyplaty-semyam-moskva.html'))
            rows.append(row(x['Запрос'],'ru','Измерения по региону Вордстата','Изучить варианты найма' if commercial else 'Найти решение и порядок действий','Измеренный основной тематический запрос','P1' if commercial else 'P2',target,'Подтверждённый архивный замер Вордстата, ноябрь 2026',status))
    # Court information queries are bound to their actual directory entries;
    # no private search performance data is embedded in this public map.
    observed = (
        ('арбитражный суд московской области канцелярия','sud-mo-arbitrazhnyy-sud-moskovskoy-oblasti-federal.html'),
        ('наро фоминский гарнизонный суд','sud-mo-naro-fominskiy-garnizonnyy-voennyy-sud-military.html'),
    )
    for q, slug in observed:
        rows.append(row(q,'ru','Московская область','Найти данные конкретного суда','Справочник судов','P3',BASE+'/'+slug,'Редакционный справочный вариант по точному названию суда','Данные о частотности не публикуются'))
    service_file=a.repo/'reports'/f'zeus-semantic-service-intents-{DATE}.tsv'
    n_service_queries=0
    if service_file.is_file():
        with service_file.open(encoding='utf-8',newline='') as f:
            for x in csv.DictReader(f,delimiter='\t'):
                for lang in ('ru','en','zh','ar'):
                    prefix='' if lang=='ru' else '/'+lang
                    u=BASE+prefix+'/'+x['slug']+'.html'
                    if u not in sitemap: raise SystemExit('missing service target: '+u)
                    rows.append(row(x[lang],lang,'Москва / МО',x['intent'],'Услуги: '+x['slug'],'P1',u,'Редакционный вариант по подтверждённому сценарию услуги','Частотность отдельно не измерена'))
                    n_service_queries+=1
    targets=set()
    queries={}
    types={}
    for x in rows:
        u=x['Основная страница']
        if not x['Запрос-кандидат'] or x['Язык']!=language(u): raise SystemExit('query language mismatch or empty: '+str(x))
        key=x['Язык'],normalize(x['Запрос-кандидат'])
        if key in queries: raise SystemExit('duplicate normalized query: '+str(key)+' '+queries[key]+' vs '+u)
        queries[key]=u
        targets.add(u)
        slug=urlparse(u).path.rsplit('/',1)[1]
        typ='Служебная навигация, не цель привлечения' if slug in utility else 'Поисковый кластер'
        x['Группа охвата']=typ
        types[u]=typ
    if sitemap != targets:
        raise SystemExit('Unmapped URLs: '+str(sorted(sitemap-targets))+'; invalid targets: '+str(sorted(targets-sitemap)))
    rows.sort(key=lambda x:(('ru','en','zh','ar').index(x['Язык']), urlparse(x['Основная страница']).path, x['Приоритет'], normalize(x['Запрос-кандидат'])))
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=COLUMNS,lineterminator='\n'); w.writeheader(); w.writerows(rows)
    stats={
      'sitemap_urls':len(sitemap), 'baseline_queries':len(baseline), 'baseline_urls':len(set(x['Основная страница'] for x in baseline)),
      'covered_urls':len(targets), 'unique_queries':len(queries), 'measured_queries':len(measured), 'measured_observations':len(evidence), 'court_reference_queries_added':len(observed), 'service_queries_added':n_service_queries, 'queries_by_language':dict(collections.Counter(x['Язык'] for x in rows)),
      'urls_by_language': dict(sorted(collections.Counter(language(x) for x in targets).items())),
      'utility_urls':sorted(u for u,t in types.items() if not t.startswith('Поисковый')),
      'promotion_urls':sum(1 for t in types.values() if t.startswith('Поисковый')), 'unmapped_or_duplicate':0
    }
    dump=json.dumps(stats,ensure_ascii=False,indent=2)+'\n'
    if a.validation: a.validation.write_text(dump,encoding='utf-8')
    print(dump, end='')

if __name__=='__main__': main()
