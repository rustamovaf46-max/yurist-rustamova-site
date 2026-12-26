#!/usr/bin/env python3
"""Idempotent, localized author signature and complete practice navigation.

Scope is the official HTTPS sitemap only; verification files are never altered.
No content, citations, structured metadata, dates, fees, contacts or old anchors are replaced by this generator.
"""
from pathlib import Path
from urllib.parse import urlsplit,unquote
from xml.etree import ElementTree as ET
from html import escape
import argparse,re
ROOT=Path(__file__).resolve().parents[1]
DOMAIN='xn--80aafwvmkbibjcl2m.xn--p1ai'
STYLE_START='<!-- Owner identity layout: start -->';STYLE_END='<!-- Owner identity layout: end -->'
SIG_START='<!-- Owner signature: start -->';SIG_END='<!-- Owner signature: end -->'
REG={
'ru':('Автор материалов сайта','Владелец сайта и ответственный за содержание','Фатима Саламудиновна Рустамова','Судебный юрист, судебный представитель; более 15 лет юридической практики.',('Член Союза юристов, судебных представителей','Член Ассоциации интеллектуальных волонтёров (АИВ)','Эксперт pro bono при Уполномоченном по защите прав предпринимателей в городе Москве'),'Направления судебного представительства',('Жилищные споры','Семейные споры','Наследственные споры','Земельные споры','Арбитражные, договорные и корпоративные споры','Пенсионные споры с СФР','Военные споры и права семей военнослужащих','Трудовые споры','Иные гражданско-правовые, договорные и имущественные споры')),
'en':('Author of the website materials','Website owner and person responsible for its content','Fatima Salamudinovna Rustamova','Legal professional and court representative; over 15 years of legal practice.',('Member of the Union of Lawyers and Court Representatives','Member of the Association of Intellectual Volunteers (AIV)','Pro bono expert affiliated with the Commissioner for the Protection of Entrepreneurs’ Rights in the City of Moscow (Business Ombudsman)'),'Areas of court representation',('Housing disputes','Family disputes','Inheritance disputes','Land disputes','Commercial, contractual and corporate disputes before Russian state commercial (arbitrazh) courts','Pension disputes with the Social Fund of Russia (SFR)','Military-service disputes and service members’ family rights','Employment disputes','Other civil disputes, including contractual and property disputes')),
'zh':('网站资料作者','网站所有者及内容负责人','法蒂玛·萨拉穆季诺芙娜·鲁斯塔莫娃','法律专业人士、诉讼代理人，拥有超过15年的法律实务经验。',('法律工作者与诉讼代理人联盟成员','智力志愿者协会（AIV）成员','莫斯科市企业家权益保护专员体系下的公益法律专家（pro bono）'),'诉讼代理领域',('住房纠纷','家庭纠纷','遗产继承纠纷','土地纠纷','俄罗斯国家商事法院审理的商事、合同及公司纠纷','与俄罗斯社会基金（SFR）有关的养老金争议','军人服役相关纠纷及军人家属权益','劳动纠纷','其他民事法律纠纷，包括合同纠纷和财产纠纷')),
'ar':('مؤلفة مواد الموقع','مالكة الموقع والمسؤولة عن محتواه','فاطمة سلامودينوفنا روستاموفا','اختصاصية قانونية وممثلة أمام المحاكم، تتمتع بخبرة تزيد على 15 عامًا في الممارسة القانونية.',('عضوة في اتحاد القانونيين وممثلي المتقاضين أمام المحاكم','عضوة في جمعية المتطوعين الفكريين (AIV)','خبيرة في العمل القانوني التطوعي (pro bono) لدى مفوّض حماية حقوق روّاد الأعمال في مدينة موسكو'),'مجالات التمثيل أمام المحاكم',('منازعات السكن','منازعات الأسرة','منازعات الميراث','منازعات الأراضي','المنازعات التجارية والتعاقدية والمتعلقة بالشركات أمام المحاكم التجارية الحكومية الروسية','منازعات المعاشات مع الصندوق الاجتماعي لروسيا (SFR)','منازعات الخدمة العسكرية وحقوق أسر العسكريين','المنازعات العمالية','منازعات مدنية أخرى، بما فيها المنازعات التعاقدية والمتعلقة بالملكية'))}
SLUGS=('zhilishchnye-spory-yurist-moskva.html','semeynye-spory-yurist-moskva.html','nasledstvennye-spory-yurist-moskva.html','zemelnye-spory-yurist-moskva.html','arbitrazhnye-spory-yurist-moskva.html','pensionnye-spory-sfr-sud-moskva.html','voennye-spory-vyplaty-semyam-moskva.html','predstavitelstvo-v-sude-moskva.html#practice-employment','predstavitelstvo-v-sude-moskva.html#practice-other-civil')
POLICY={'privacy-policy.html','analytics-consent.html','personal-data-consent.html','kontakty.html','index.html','publikatsii-i-nauchnye-raboty.html','professionalnye-meropriyatiya.html','bezvozmezdnaya-pomoshch-i-sotrudnichestvo.html'}
def site_pages(root=ROOT):
 pages=[]
 for loc in ET.parse(root/'sitemap.xml').getroot().findall('.//{*}loc'):
  u=urlsplit(loc.text)
  if u.scheme!='https' or u.netloc!=DOMAIN or u.query or u.fragment:raise ValueError(loc.text)
  name=unquote(u.path).strip('/') or 'index.html'
  if name in {'en','zh','ar'}:name+='/index.html'
  if not re.fullmatch(r'(?:(?:en|zh|ar)/)?[A-Za-z0-9-]+\.html',name):raise ValueError(name)
  pages.append(name)
 if len(set(pages))!=len(pages):raise ValueError('duplicate sitemap path')
 return pages
def lang_for(name):return name.split('/')[0] if '/' in name else 'ru'
def hrefs(lang):
 prefix='/' if lang=='ru' else '/'+lang+'/'
 return [prefix+s for s in SLUGS]
def full_links(lang,cls='owner-full-practice-links'):
 return '<ul class="'+cls+'">'+''.join(f'<li><a href="{escape(h)}">{escape(a)}</a></li>' for h,a in zip(hrefs(lang),REG[lang][6]))+'</ul>'
def block(name):
 lang=lang_for(name);title,owner,person,role,reg,head,labels=REG[lang]
 text=owner if Path(name).name in POLICY else title
 original='' if lang=='ru' else '<span lang="ru" dir="ltr"> (Фатима Саламудиновна Рустамова)</span>'
 return (SIG_START+'<aside class="site-owner-signature" aria-label="'+escape(text)+'"><p class="site-owner-title">'+escape(text)+'</p><p><strong class="site-owner-name">'+escape(person)+'</strong>'+original+'</p><p class="site-owner-role">'+escape(role)+'</p><ul class="site-owner-regalia">'+''.join('<li>'+escape(x)+'</li>' for x in reg)+'</ul><nav class="site-owner-practice" aria-label="'+escape(head)+'"><p class="site-owner-title">'+escape(head)+'</p>'+full_links(lang,'owner-practice-links')+'</nav></aside>'+SIG_END)
def remove(text,a,b):
 text=re.sub(re.escape(a)+r'.*?'+re.escape(b),'',text,flags=re.S)
 if a in text or b in text:raise ValueError('unpaired managed markers')
 return text
def transform(text,name):
 text=remove(remove(text,STYLE_START,STYLE_END),SIG_START,SIG_END)
 if len(re.findall(r'</head\s*>',text,re.I))!=1 or len(re.findall(r'</body\s*>',text,re.I))!=1:raise ValueError(name+' invalid head/body')
 lang=lang_for(name);prefix='assets/' if lang=='ru' else '../assets/'
 style=STYLE_START+'<link rel="stylesheet" href="'+prefix+'owner-site-consistency.css">'+STYLE_END
 at=re.search(r'</head\s*>',text,re.I).start()
 contact=text.find('<!-- Owner contact channels: start -->',0,at)
 if contact>=0:at=contact
 text=text[:at]+style+text[at:]
 footer=list(re.finditer(r'</footer\s*>',text,re.I));main=list(re.finditer(r'</main\s*>',text,re.I));
 if len(footer)>1:raise ValueError(name+' ambiguous footer')
 if footer:at=footer[0].start();insert=block(name)
 elif len(main)==1:at=main[0].end();insert='<footer>'+block(name)+'</footer>'
 else:raise ValueError(name+' no safe footer')
 return text[:at]+insert+text[at:]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');a=p.parse_args();pages=site_pages();changed=[]
 for name in pages:
  path=ROOT/name; old=path.read_text(encoding='utf-8');new=transform(old,name)
  if new!=old:changed.append(name)
  if new!=old and not a.check:path.write_text(new,encoding='utf-8')
 print(f'Public sitemap pages: {len(pages)}; '+('need correction' if a.check else 'updated')+f': {len(changed)}');
 if a.check and changed:
  print('\n'.join(changed[:30]));raise SystemExit(1)
if __name__=='__main__':main()
