"""Professional sections are destination pages, not editorial library articles."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlparse, urlsplit
from xml.etree import ElementTree as ET
import re, unittest, json
ROOT=Path(__file__).resolve().parents[1]
SLUGS=('professionalnye-meropriyatiya.html','publikatsii-i-nauchnye-raboty.html','bezvozmezdnaya-pomoshch-i-sotrudnichestvo.html')
PREFIXES=('','en/','zh/','ar/')
BASE='https://xn--80aafwvmkbibjcl2m.xn--p1ai/'
class Doc(HTMLParser):
 def __init__(self,text):
  super().__init__();self.ids=set();self.hrefs=[];self.h1=0;self.feed(text)
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if a.get('id'):self.ids.add(a['id'])
  if tag=='a' and a.get('href'):self.hrefs.append(a['href'])
  if tag=='h1':self.h1+=1
class ProfessionalSections(unittest.TestCase):
 def test_navigation_and_canonical(self):
  sm={x.text for x in ET.parse(ROOT/'sitemap.xml').findall('.//{*}loc')}
  library=(ROOT/'sudebnaya-praktika-i-obraztsy.html').read_text()
  profile=Doc((ROOT/'o-yuriste-fatima-rustamova.html').read_text())
  self.assertIn('publikatsii-i-issledovaniya',profile.ids)
  for slug in SLUGS:
   self.assertIn('/'+slug,profile.hrefs)
   self.assertNotIn('class="legal-article" href="/'+slug+'"',library)
   for prefix in PREFIXES:
    rel=prefix+slug
    with self.subTest(page=rel):
     source=(ROOT/rel).read_text();d=Doc(source);self.assertEqual(d.h1,1)
     self.assertIn(BASE+rel,sm);self.assertIn(f'rel="canonical" href="{BASE+rel}"',source)
     self.assertNotIn('<form ',source.lower())
     for other in SLUGS:
      if slug!=other:self.assertIn('/'+prefix+other,d.hrefs)
     for other in PREFIXES:self.assertIn('/'+other+slug,d.hrefs)
     home=Doc((ROOT/(prefix+'index.html')).read_text());self.assertIn('/'+rel,home.hrefs)
     self.assertIn('id="analytics-consent-script"',source)
     if not prefix:self.assertIn('<a href="/analytics-consent.html#settings" data-analytics-settings>',source)
     for href in ('tel:+79099282398','https://max.ru/u/f9LHodD0cOJXOThelfL4zEZsDHL2apF2b_WxxjVt948nXhHX6XZt-opsspM'):
      self.assertEqual(d.hrefs.count(href),3,(rel,href))
     self.assertIn('class="mobile-bottom"',source)
     self.assertIn('class="actions cta-panel"',source)
     self.assertIn('padding-block-end:calc(82px + env(safe-area-inset-bottom))',source)
 def test_event_statuses_and_public_sources(self):
  for p in PREFIXES:
   s=(ROOT/(p+SLUGS[0])).read_text();d=Doc(s)
   self.assertTrue({'upcoming','completed'}<=d.ids)
   for link in ['https://bclub-ngo.ru/deyatelnost/plan-meropriyatij/','https://rutube.ru/video/cdec2b2b352eb59fa7d1547d72aa74df/','https://www.urvak.ru/upload/jo/press-reliz-konferentsiya-21-dekabrya.pdf']:
    self.assertIn(link,d.hrefs)
 def test_publications_status_and_historical_links(self):
  required=set(json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls'])
  self.assertGreaterEqual(len(required),166)
  baseline=None
  def key(url):
   parts=urlsplit(url);host=parts.hostname or '';path=parts.path.rstrip('/')
   if host in ('dzen.ru','m.dzen.ru'):return 'dzen:'+path
   if host.endswith('9111.ru'):
    m=re.search(r'/(\d+)-',path)
    if m:return '9111:'+m.group(1)
   if host=='tenchat.ru':
    m=re.search(r'/(\d+)-',path)
    if m:return 'tenchat:'+m.group(1)
   if host=='zakon.ru':
    path=re.sub(r'/(\d{4})/0?(\d+)/0?(\d+)/',r'/\1/\2/\3/',path)
   return host+path
  for p in PREFIXES:
   s=(ROOT/(p+SLUGS[1])).read_text();d=Doc(s)
   self.assertTrue({'journals','editorial','professional'}<=d.ids)
   cards=re.findall(r'<li class="pubitem">.*?</li>',s,re.S)
   links=[]
   for card in cards:
    urls=Doc(card).hrefs
    self.assertEqual(len(urls),1,(p,card[:120]))
    self.assertTrue(urls[0].startswith('https://'),(p,urls[0]))
    links.append(urls[0])
   self.assertEqual(len(set(map(key,links))),len(links),(p,'duplicate article identifier'))
   linked=set(links)
   self.assertTrue(required<=linked,(p,sorted(required-linked)))
   if baseline is None:baseline=linked
   else:self.assertEqual(linked,baseline,(p,'catalog coverage differs between languages'))
   milk_link='https://xn--80aaowedegbx6b7a3h.xn--p1ai/articles/tekhnologii/kak-kooperativ-dobilsya-kompensatsii-za-remont-molochnogo-tsekha/'
   pending_credit={
    '':'Редакционная адаптация материала, направленного Фатимой Рустамовой; указание имени автора в публикации уточняется с редакцией.',
    'en/':'Editorial adaptation of material submitted by Fatima Rustamova; the author’s name credit in the publication is being clarified with the editors.',
    'zh/':'编辑部根据法蒂玛·鲁斯塔莫娃提交的材料进行改编；刊载时的作者署名正在与编辑部核实。',
    'ar/':'معالجة تحريرية لمادة قدّمتها فاطمة رستاموفا؛ ويجري التحقق مع هيئة التحرير من ذكر اسم المؤلفة في المنشور.',
   }[p]
   self.assertEqual(d.hrefs.count(milk_link),1,(p,milk_link))
   editorial=s.split('<section id="editorial">',1)[1].split('</section>',1)[0]
   milk_item=next(item for item in editorial.split('<li class="pubitem">') if milk_link in item)
   self.assertIn('Как кооператив добился компенсации за ремонт молочного цеха',milk_item)
   self.assertIn('2026-12-27',milk_item)
   self.assertIn(pending_credit,milk_item)
   for link in ["https://pravoved.ru/lawyer/4568607/blog/spishutsya-li-alimenty-pri-vnesudebnom-bankrotstve-cherez-mfc/","https://pravoved.ru/lawyer/4568607/blog/dolg-pogashen-no-ogranichenie-na-vyezd-ostalos-chto-proverit-u-pristava/","https://teletype.in/@fatima-rustamova/-QKXS_RNwci","https://zakon.ru/blog/2026/12/26/kogda_arbitrazh_primet_vstrechnyj_isk","https://zakon.ru/blog/2026/12/26/sud_udovletvoril_odno_trebovanie_iz_dvuh_podelyat_li_rashody_porovnu","https://pub.9111.ru/legal/25143709-dva-iska--odno-delo-kak-sohranit-samostoyatelnost-trebovaniy-posle-obedineniya/"]:
    self.assertEqual(d.hrefs.count(link),1,(p,link))
   self.assertEqual(d.hrefs.count('https://zakon.ru/blog/2026/12/26/finansovyj_upravlyayuschij_i_zatyagivanie_bankrotstva_gde_prohodit_granica_professionalnoj_otvetstve'),1)
   self.assertEqual(d.hrefs.count('https://dzen.ru/a/ay7zVXwwMgo1_JH5'),1)
   self.assertIn('/o-yuriste-fatima-rustamova.html#publikatsii-i-issledovaniya',d.hrefs)
   self.assertIn('<details>',s)
 def test_professional_scope_and_pending_access(self):
  for p in PREFIXES:
   s=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(s)
   self.assertIn('pending-access',d.ids)
   self.assertNotIn('literary',d.ids)
   self.assertNotIn('#literary',d.hrefs)
   # Only individual professional or philosophical articles explicitly approved for this catalogue
   # may be added here; never reintroduce the author profile or poetry archive.
   approved_stihi_articles={'https://stihi.ru/2027/01/02/228':('Право, которого нет в графе','2027-01-02'),'https://stihi.ru/2026/12/29/496':('Обычай и справедливость','2026-12-29'),'https://stihi.ru/2026/12/30/768':('Независимость судьи и ответственность в отставке','2026-12-30'),'https://stihi.ru/2026/12/31/8934':('Реестровая ошибка в границах участка почему нельзя','2026-12-31')}
   self.assertCountEqual([href for href in d.hrefs if 'stihi.ru' in href], approved_stihi_articles)
   stihi_section=s.split('id="platform-13"',1)[1].split('</section>',1)[0]
   stihi_cards=re.findall(r'<li class="pubitem">.*?</li>',stihi_section,re.S)
   self.assertEqual(len(stihi_cards),len(approved_stihi_articles))
   self.assertEqual(Doc(stihi_cards[0]).hrefs,['https://stihi.ru/2027/01/02/228'],(p,"newest Stihi.ru article must appear first"))
   verified={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
   for link,(title,date) in approved_stihi_articles.items():
    matching=[card for card in stihi_cards if Doc(card).hrefs==[link]]
    self.assertEqual(len(matching),1,(p,link))
    self.assertIn(title,matching[0]);self.assertIn(date,matching[0])
    self.assertIn('<b>'+verified[p]+'</b>',matching[0])
   # Proza.ru also permits only explicitly approved direct professional essays.
   # The profile and literary archive remain outside this catalogue.
   approved_proza_articles={'https://proza.ru/2027/01/02/52':('Две меры справедливости когда отменённое наказание','2027-01-02'),'https://proza.ru/2027/01/01/2377':('Слова на экране между свободой высказаться и право','2027-01-01'),'https://proza.ru/2026/12/29/135':('О чём договориться заранее','2026-12-29'),'https://proza.ru/2026/12/30/249':('Сорвало путешествие - кто вернёт деньги туристу','2026-12-30'),'https://proza.ru/2026/12/31/2301':('Годовая премия после увольнения','2026-12-31')}
   self.assertCountEqual([href for href in d.hrefs if 'proza.ru' in href], approved_proza_articles)
   proza_section=s.split('id="platform-14"',1)[1].split('</section>',1)[0]
   proza_cards=re.findall(r'<li class="pubitem">.*?</li>',proza_section,re.S)
   self.assertEqual(len(proza_cards),len(approved_proza_articles))
   self.assertEqual(Doc(proza_cards[0]).hrefs,['https://proza.ru/2027/01/02/52'],(p,"newest Proza.ru article must appear first"))
   for link,(title,date) in approved_proza_articles.items():
    matching=[card for card in proza_cards if Doc(card).hrefs==[link]]
    self.assertEqual(len(matching),1,(p,link))
    self.assertIn(title,matching[0]);self.assertIn(date,matching[0])
    self.assertIn('<b>'+verified[p]+'</b>',matching[0])
   # Only these approved direct Author.Today works may appear; no profile/archive.
   approved_author_today={'https://author.today/work/710156':('Свобода, которая умеет остановиться','2026-12-29'),'https://author.today/work/711642':('Приставы вернули исполнительский сбор с опозданием. Можно ли взыскать проценты?','2027-01-01')}
   author_today_confirmed={'':'Публикация подтверждена в кабинете; гостевой доступ не перепроверен','en/':'Publication confirmed in the account; guest access not rechecked','zh/':'已在账户中确认发布；访客访问尚未复核','ar/':'تم تأكيد النشر في الحساب؛ لم تُراجع إتاحة الزوار'}
   self.assertCountEqual([href for href in d.hrefs if 'author.today' in href], approved_author_today)
   author_today_section=s.split('id="platform-15"',1)[1].split('</section>',1)[0]
   author_today_cards=re.findall(r'<li class="pubitem">.*?</li>',author_today_section,re.S)
   self.assertEqual(len(author_today_cards),len(approved_author_today))
   self.assertEqual(Doc(author_today_cards[0]).hrefs,['https://author.today/work/711642'],(p,'newest Author.Today work must appear first'))
   for link,(title,date) in approved_author_today.items():
    matching=[card for card in author_today_cards if Doc(card).hrefs==[link]]
    self.assertEqual(len(matching),1,(p,link))
    self.assertIn(title,matching[0]);self.assertIn(date,matching[0])
    badge=author_today_confirmed[p] if link=='https://author.today/work/711642' else verified[p]
    self.assertIn('<b>'+badge+'</b>',matching[0])
   self.assertIn('https://dzen.ru/id/614765cb00f4102c84688306',d.hrefs)
   self.assertIn('https://pravoved.ru/lawyer/4568607/blog/',d.hrefs)
   items=re.findall(r'<li class="pubitem">[^<]*(?:.*?)</li>',s,re.S)
   required=set(json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls'])
   item_urls=[href for item in items for href in Doc(item).hrefs]
   self.assertEqual(len(item_urls),len(set(item_urls)))
   self.assertTrue(required<=set(item_urls))
   mel='https://mel.fm/blog/zashchitnik-rustamova/81965-spor-v-shkole'
   self.assertEqual(d.hrefs.count(mel),1)
   self.assertTrue(all(mel not in item for item in items))
   self.assertIn('HTTP 404',s)
 def test_pravoved_2026_12_26_contextual_backlink(self):
  d=Doc((ROOT/'izmenenie-plana-restrukturizatsii-dolgov-grazhdanina-vs-2026.html').read_text())
  self.assertEqual(d.hrefs.count('https://pravoved.ru/lawyer/4568607/blog/spishutsya-li-alimenty-pri-vnesudebnom-bankrotstve-cherez-mfc/'),1)
 def test_pravoved_2026_12_27_publication_and_contextual_links(self):
  link='https://pravoved.ru/lawyer/4568607/blog/sud-predlozhil-bankrotstvo-cherez-mfc-kak-postupit-s-zayavleniem-v-arbitrazhnom-sude/'
  title='Суд предложил банкротство через МФЦ: как поступить с заявлением в арбитражном суде?'
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text();d=Doc(public)
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   section=public.split('id="platform-1"',1)[1].split('</section>',1)[0]
   cards=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)
   matching=[card for card in cards if link in card]
   self.assertEqual(len(matching),1,(p,link))
   self.assertEqual(matching[0],cards[5],(p,'27 December card must remain sixth after 1 January and 31 December records'))
   self.assertIn(title,matching[0]);self.assertIn('2026-12-27',matching[0]);self.assertIn(link,matching[0])
   article=(ROOT/(p+'bankrotstvo-grazhdanina-garantii-spisaniya-dolgov-2026.html')).read_text();d=Doc(article)
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   self.assertIn('"datePublished":"2026-12-26"',article)
   self.assertIn('"dateModified":"2026-12-27"',article)
   self.assertIn('property="article:modified_time" content="2026-12-27"',article)
 def test_pravoved_2026_12_29_publication(self):
  link='https://pravoved.ru/lawyer/4568607/blog/sud-ne-soglasen-s-tehnicheskim-zaklyucheniem-kogda-prosit-dopolnitelnuyu-ekspertizu/'
  title='Суд не согласен с техническим заключением: когда просить дополнительную экспертизу'
  verified={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text();d=Doc(public)
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   section=public.split('id="platform-1"',1)[1].split('</section>',1)[0]
   second=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[4]
   self.assertIn(title,second);self.assertIn('2026-12-29',second);self.assertIn(link,second)
   self.assertIn('<b>'+verified[p]+'</b>',second)
 def test_telegram_2026_12_31_publication(self):
  link='https://t.me/fatima_rustamova_pravo/6'
  title='Гаражная амнистия: красные линии не всегда означают отказ'
  verified={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  updated={'':'Обновлено: 2 января 2027 г.','en/':'Updated: 2 January 2027','zh/':'更新：2027年1月2日','ar/':'تحديث: 2 يناير 2027'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   section=public.split('id="platform-16"',1)[1].split('</section>',1)[0]
   item=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)
   self.assertEqual(len(item),3)
   self.assertEqual(Doc(item[2]).hrefs,[link])
   self.assertIn(title,item[2]);self.assertIn('2026-12-31',item[2])
   self.assertIn('<b>'+verified[p]+'</b>',item[2])
   self.assertIn('<p>'+updated[p]+'</p>',public)
   self.assertIn('"dateModified":"2027-01-02"',public)
 def test_telegram_2027_01_01_publication(self):
  link='https://t.me/fatima_rustamova_pravo/9'
  title='30 лет работы в Таджикистане: почему российская пенсия не назначается автоматически'
  status={'': 'Публикация подтверждена в публичном канале; гостевой доступ не подтверждён', 'en/': 'Publication confirmed in the public channel; guest access not verified', 'zh/': '已确认在公开频道发布；尚未核实访客访问', 'ar/': 'تم تأكيد النشر في القناة العامة؛ لم يُتحقق من إتاحة الوصول للزوار'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   self.assertEqual(Doc(public).hrefs.count(link),1)
   section=public.split('id="platform-16"',1)[1].split('</section>',1)[0]
   items=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)
   self.assertEqual(len(items),3)
   self.assertEqual(Doc(items[1]).hrefs,[link])
   self.assertIn(title,items[1]);self.assertIn('2027-01-01',items[1])
   self.assertIn('<b>'+status[p]+'</b>',items[1])
 def test_max_2027_01_01_catalogue_channel_and_publication(self):
  channel='https://max.ru/channel_fatima_rustamova_pravo'
  link=channel+'/AaLOAp39MV0'
  title='Можно ли уменьшить цену муниципального контракта из-за налогового режима подрядчика?'
  confirmed={'':'Публикация подтверждена в кабинете; гостевой доступ не перепроверен','en/':'Publication confirmed in the account; guest access not rechecked','zh/':'已在账户中确认发布；访客访问尚未复核','ar/':'تم تأكيد النشر في الحساب؛ لم تُراجع إتاحة الزوار'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  self.assertNotIn(channel,required)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   self.assertEqual(d.hrefs.count(channel),1)
   self.assertEqual(d.hrefs.count(link),1)
   self.assertEqual(d.hrefs.count('#platform-17'),1)
   section=public.split('id="platform-17"',1)[1].split('</section>',1)[0]
   self.assertIn(channel,Doc(section).hrefs)
   cards=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)
   self.assertEqual(len(cards),2)
   self.assertEqual(Doc(cards[1]).hrefs,[link])
   self.assertIn('<h4 lang="ru" dir="ltr">'+title+'</h4>',cards[1])
   self.assertIn('2027-01-01',cards[1])
   self.assertIn('<b>'+confirmed[p]+'</b>',cards[1])
 def test_whatsapp_platform_and_semantic_metadata(self):
  link='https://chat.whatsapp.com/BuCWlbvLdpAERPbh4g4Cj3'
  telegram='https://t.me/fatima_rustamova_pravo'
  max_channel='https://max.ru/channel_fatima_rustamova_pravo'
  manifest=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertNotIn(link,manifest)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   for href in (link,telegram,max_channel,'#platform-16','#platform-17','#platform-18'):
    self.assertEqual(d.hrefs.count(href),1,(p,href))
   section=public.split('id="platform-18"',1)[1].split('</section>',1)[0]
   self.assertEqual(Doc(section).hrefs,[link])
   self.assertNotIn('class="pubitem"',section)
   desc=re.search(r'<meta name="description" content="([^"]+)">',public)[1]
   keywords=re.search(r'<meta name="keywords" content="([^"]+)">',public)[1]
   self.assertIn('<meta property="og:description" content="'+desc+'">',public)
   self.assertIn('"description":"'+desc+'"',public)
   for name in ('Telegram','MAX','WhatsApp'):
    self.assertIn(name,desc);self.assertIn(name,keywords)
 def test_klerk_public_2026_12_31(self):
  publications=[
   ('https://www.klerk.ru/user/2742674/726942/','Гарантийный ремонт затянулся: как суд оценивает неустойку за невозврат денег'),
   ('https://www.klerk.ru/user/2742674/726941/','Дробление бизнеса: почему взаимозависимость компаний еще не доказывает налогового нарушения'),
  ]
  verified={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  for link,title in publications:
   self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   section=public.split('id="platform-3"',1)[1].split('</section>',1)[0]
   cards=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)
   for card,(link,title) in zip(cards[:2],publications):
    self.assertEqual(Doc(public).hrefs.count(link),1)
    self.assertEqual(Doc(card).hrefs,[link])
    self.assertIn('<h4 lang="ru" dir="ltr">'+title+'</h4>',card)
    self.assertIn('<b>'+verified[p]+'</b>',card)
    self.assertIn('2026-12-31',card)
 def test_vc_public_2027_01_01(self):
  link='https://vc.ru/id5658530/3367916-obzhalovanie-otkaza-v-dopuske-k-bankrotnym-torgam-iz-za-zadatka'
  title='Заявку на банкротные торги отклонили из-за задатка: куда обращаться участнику'
  verified={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   self.assertEqual(Doc(public).hrefs.count(link),1)
   section=public.split('id="platform-2"',1)[1].split('</section>',1)[0]
   cards=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)
   self.assertEqual(Doc(cards[0]).hrefs,[link])
   self.assertIn('<h4 lang="ru" dir="ltr">'+title+'</h4>',cards[0])
   self.assertIn('<b>'+verified[p]+'</b>',cards[0])
   self.assertIn('2027-01-01',cards[0])
   self.assertLess(section.index(link),section.index('<details>'))
 def test_masshtab_editor_confirmed_2027_01_01(self):
  link='https://mat-labs.ru/masshtab/blogi/kupili-dolyu-v-ooo-i-predyavili-isk-na-196'
  title='Купили долю в ООО и предъявили иск на 120 млн рублей. Почему проверять старые сделки нужно до покупки'
  confirmed={'':'Публикация подтверждена редакцией; гостевой доступ не перепроверен','en/':'Publication confirmed by the editors; guest access not rechecked','zh/':'编辑部已确认发表；访客访问尚未复核','ar/':'أكّدت هيئة التحرير النشر؛ ولم تُراجع إتاحة الزوار'}
  date_label={'':'подтверждение: 2027-01-01','en/':'confirmation: 2027-01-01','zh/':'确认日期：2027-01-01','ar/':'تاريخ التأكيد: 2027-01-01'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   self.assertEqual(Doc(public).hrefs.count(link),1)
   section=public.split('id="editorial"',1)[1].split('</section>',1)[0]
   cards=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)
   self.assertEqual(Doc(cards[0]).hrefs,[link])
   self.assertIn('<h4 lang="ru" dir="ltr">'+title+'</h4>',cards[0])
   self.assertIn('<b>'+confirmed[p]+'</b>',cards[0])
   self.assertIn(date_label[p],cards[0])
 def test_pravoved_2026_12_30_publication(self):
  link='https://pravoved.ru/lawyer/4568607/blog/administraciya-otkazala-soglasovat-granicy-uchastka-iz-za-ih-slozhnoy-formy-chto-neobhodimo-dokazat/'
  title='Администрация отказала согласовать границы участка из-за их сложной формы: что необходимо доказать'
  verified={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   section=public.split('id="platform-1"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[3]
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2026-12-30',first)
   self.assertIn('<b>'+verified[p]+'</b>',first)
 def test_pravoved_2026_12_31_archive_confirmed(self):
  publications=[
   ('https://pravoved.ru/lawyer/4568607/blog/kassaciya-izmenila-doli-byvshih-suprugov-v-zemelnom-uchastke-kogda-sud-vyhodit-za-predely-svoih-polnomochiy/','Кассация изменила доли бывших супругов в земельном участке: когда суд выходит за пределы своих полномочий?'),
   ('https://pravoved.ru/lawyer/4568607/blog/sluzhebnoe-zhile-posle-uvolneniya-iz-rosgvardii-pochemu-vazhno-proverit-zhilischnye-garantii/','Служебное жильё после увольнения из Росгвардии: почему важно проверить жилищные гарантии'),
  ]
  confirmed={'':'Публикация подтверждена в публичном архиве; гостевой доступ не перепроверен','en/':'Publication confirmed in the public archive; guest access not rechecked','zh/':'公开档案中已确认发布；访客访问尚未复核','ar/':'تم تأكيد النشر في الأرشيف العام؛ لم تُراجع إتاحة الزوار'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  for link,_ in publications:
   self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-1"',1)[1].split('</section>',1)[0]
   items=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)
   self.assertGreaterEqual(len(items),6)
   for item,(link,title) in zip(items[1:3],publications):
    self.assertEqual(d.hrefs.count(link),1,(p,link))
    self.assertEqual(Doc(item).hrefs,[link])
    self.assertIn(title,item)
    self.assertIn('2026-12-31',item)
    self.assertIn('<b>'+confirmed[p]+'</b>',item)
 def test_pravoved_2027_01_01_profile_confirmed(self):
  link='https://pravoved.ru/lawyer/4568607/blog/avtomobil-s-interfeysom-na-kitayskom-kogda-prodavec-dolzhen-vernut-dengi-za-pokupku/'
  title='Автомобиль с интерфейсом на китайском: когда продавец должен вернуть деньги за покупку?'
  confirmed={"": "Публикация подтверждена в профиле автора; гостевой доступ не проверен", "en/": "Publication confirmed in the author's profile; guest access not verified", "zh/": "作者个人主页已确认发布；尚未核实访客访问", "ar/": "تم تأكيد النشر في الملف الشخصي للمؤلفة؛ لم يُتحقق من وصول الزوار"}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-1"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[0]
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2027-01-01',first)
   self.assertIn('noindex,follow',first)
   self.assertIn('<b>'+confirmed[p]+'</b>',first)
 def test_9111_2026_12_30_publication(self):
  link='https://pub.9111.ru/legal/25146822-dogovor-ipoteki-priznali-nedeystvitelnim/'
  title='Договор ипотеки признали недействительным. Почему квартира, проданная с торгов, не возвращается автоматически?'
  verified={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   section=public.split('id="platform-7"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[3]
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2026-12-30',first)
   self.assertIn('<b>'+verified[p]+'</b>',first)
 def test_9111_2026_12_31_publications(self):
  publications=[
   ('https://pub.9111.ru/legal/25147874-semya-viigrala-spor-o-detskom-posobii/','Семья выиграла спор о детском пособии. Может ли СФР отменить решение, если пропустил апелляцию?'),
   ('https://pub.9111.ru/legal/25147865-sud-ogranichil-viplatu-za-nedostatki-otdelki-tremya-protsentami/','Суд ограничил выплату за недостатки отделки тремя процентами. Когда можно пересмотреть решение?'),
  ]
  verified={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  for link,_ in publications:
   self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-7"',1)[1].split('</section>',1)[0]
   items=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)
   self.assertGreaterEqual(len(items),4)
   for item,(link,title) in zip(items[1:3],publications):
    self.assertEqual(d.hrefs.count(link),1,(p,link))
    self.assertEqual(Doc(item).hrefs,[link])
    self.assertIn(title,item)
    self.assertIn('2026-12-31',item)
    self.assertIn('<b>'+verified[p]+'</b>',item)
 def test_9111_2027_01_01_publication(self):
  link='https://pub.9111.ru/legal/25148357-vi-viigrali-spor-s-finansovim-upravlyayushchim-a-bankrotstvo-zavershilos/'
  title='Вы выиграли спор с финансовым управляющим, а банкротство завершилось. Кто вернёт судебные расходы?'
  verified={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-7"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[0]
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2027-01-01',first)
   self.assertIn('<b>'+verified[p]+'</b>',first)
 def test_dzen_2026_12_30_author_confirmed(self):
  link='https://m.dzen.ru/a/azQtb8nMHBZ63v_i'
  title='ОСАГО выплатило 400 тысяч, а ремонт стоит дороже: с кого требовать разницу?'
  author_confirmed={'': 'Размещение подтверждено автором; открытый доступ независимо не проверен', 'en/': 'Placement confirmed by the author; public access not independently verified', 'zh/': '作者确认已发布；公开访问尚未独立核实', 'ar/': 'أكدت المؤلفة النشر؛ لم يُتحقق من الإتاحة العامة بصورة مستقلة'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   section=public.split('id="platform-8"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[4]
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2026-12-30',first)
   self.assertIn('<b>'+author_confirmed[p]+'</b>',first)
 def test_dzen_2026_12_31_author_confirmed(self):
  publications=[
   ('https://dzen.ru/a/azaf_k4U412L7HdZ','Купили смартфон с дефектом? Почему в претензии важно указать, как получить деньги'),
   ('https://dzen.ru/a/azaiSB0JwX_ex1Lv','Парашютистка приземлилась на капот: кто должен возместить ущерб зрителю фестиваля?'),
  ]
  author_confirmed={'': 'Размещение подтверждено автором; открытый доступ независимо не проверен', 'en/': 'Placement confirmed by the author; public access not independently verified', 'zh/': '作者确认已发布；公开访问尚未独立核实', 'ar/': 'أكدت المؤلفة النشر؛ لم يُتحقق من الإتاحة العامة بصورة مستقلة'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  for link,_ in publications:
   self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-8"',1)[1].split('</section>',1)[0]
   items=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)
   self.assertGreaterEqual(len(items),5)
   for item,(link,title) in zip(items[2:4],publications):
    self.assertEqual(d.hrefs.count(link),1,(p,link))
    self.assertEqual(Doc(item).hrefs,[link])
    self.assertIn(title,item)
    self.assertIn('2026-12-31',item)
    self.assertIn('<b>'+author_confirmed[p]+'</b>',item)
 def test_dzen_2027_01_01_author_confirmed(self):
  link='https://dzen.ru/a/azgJRHmUDzMnz-dB'
  title='Строительный мусор убрали из леса, но потребовали почти 16 млн рублей: что должен проверить суд'
  author_confirmed={'': 'Размещение подтверждено автором; открытый доступ независимо не проверен', 'en/': 'Placement confirmed by the author; public access not independently verified', 'zh/': '作者确认已发布；公开访问尚未独立核实', 'ar/': 'أكدت المؤلفة النشر؛ لم يُتحقق من الإتاحة العامة بصورة مستقلة'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-8"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[1]
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2027-01-01',first)
   self.assertIn('<b>'+author_confirmed[p]+'</b>',first)
 def test_dzen_2027_01_02_native_confirmed(self):
  link='https://dzen.ru/a/azjQkC1r9W0AliFU'
  title='После целевой ординатуры врач не вышла на работу. Почему спор о 500 тысячах вернули в кассацию'
  native_confirmed={'': 'Размещение подтверждено в авторизованном кабинете; гостевой доступ независимо не проверен', 'en/': 'Placement confirmed in the signed-in account; guest access not independently verified', 'zh/': '已在登录的账户中确认发布；尚未独立核实游客访问', 'ar/': 'تأكد النشر في حساب المؤلفة بعد تسجيل الدخول؛ لم يُتحقق من وصول الزائر بصورة مستقلة'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-8"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[0]
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2027-01-02',first)
   self.assertIn('<b>'+native_confirmed[p]+'</b>',first)
 def test_teletype_2026_12_30_publication(self):
  link='https://teletype.in/@fatima-rustamova/HOZmHJXvZYW'
  title='Супруги разделили имущество у нотариуса. Может ли суд уменьшить согласованную выплату вдвое?'
  verified={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   section=public.split('id="platform-9"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[3]
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2026-12-30',first)
   self.assertIn('<b>'+verified[p]+'</b>',first)
 def test_teletype_2026_12_31_archive_confirmed(self):
  publications=[
   ('https://teletype.in/@fatima-rustamova/pQWX_bxa0oB','Камеры соседа видят ваш двор: где заканчивается право на видеонаблюдение?'),
   ('https://teletype.in/@fatima-rustamova/F3G5ywn302F','Один собственник против продления аренды сельхозземли: что решил Верховный Суд'),
  ]
  confirmed={'':'Публикация подтверждена в архиве; гостевой доступ не перепроверен','en/':'Publication confirmed in the archive; guest access not rechecked','zh/':'已在档案中确认发布；访客访问尚未复核','ar/':'تم تأكيد النشر في الأرشيف؛ لم تُراجع إتاحة الزوار'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  for link,_ in publications:
   self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-9"',1)[1].split('</section>',1)[0]
   items=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)
   self.assertGreaterEqual(len(items),4)
   for item,(link,title) in zip(items[1:3],publications):
    self.assertEqual(d.hrefs.count(link),1,(p,link))
    self.assertEqual(Doc(item).hrefs,[link])
    self.assertIn(title,item)
    self.assertIn('2026-12-31',item)
    self.assertIn('<b>'+confirmed[p]+'</b>',item)
 def test_teletype_2027_01_01_publication(self):
  link='https://teletype.in/@fatima-rustamova/e2JUo8vkmpm'
  title='Бабушка была опекуном: почему это не исключило признания её фактическим воспитателем погибшего военнослужащего'
  verified={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-9"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[0]
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2027-01-01',first)
   self.assertIn('<b>'+verified[p]+'</b>',first)
 def test_tenchat_2026_12_30_publication(self):
  link='https://tenchat.ru/media/6503021-odin-proyekt-dva-podryadchika-kak-izbezhat-dvoynoy-oplaty-rabot'
  title='Один проект, два подрядчика: как избежать двойной оплаты работ'
  verified={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   section=public.split('id="platform-6"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[4]
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2026-12-30',first)
   self.assertIn('<b>'+verified[p]+'</b>',first)
 def test_tenchat_2026_12_31_publications(self):
  publications=[
   ('https://tenchat.ru/media/6508841-ooo-isklyuchili-iz-yegryul-mozhet-li-kreditor-vzyskat-dolg-s-direktora','ООО исключили из ЕГРЮЛ: может ли кредитор взыскать долг с директора?'),
   ('https://tenchat.ru/media/6508832-samovyvoz-kto-otvechayet-za-zaderzhku-s-polucheniyem-tovara','Самовывоз: кто отвечает за задержку с получением товара?'),
  ]
  confirmed={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  for link,_ in publications:
   self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-6"',1)[1].split('</section>',1)[0]
   items=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)
   self.assertGreaterEqual(len(items),5)
   for item,(link,title) in zip(items[2:4],publications):
    self.assertEqual(d.hrefs.count(link),1,(p,link))
    self.assertEqual(Doc(item).hrefs,[link])
    self.assertIn(title,item)
    self.assertIn('2026-12-31',item)
    self.assertIn('<b>'+confirmed[p]+'</b>',item)
 def test_tenchat_2027_01_01_publication(self):
  link='https://tenchat.ru/media/6510680-8-mln-rubley-garantiynogo-uderzhaniya-chto-proveryat'
  title='8 млн рублей гарантийного удержания: что проверять'
  verified={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-6"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[1]
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2027-01-01',first)
   self.assertIn('<b>'+verified[p]+'</b>',first)
 def test_tenchat_2027_01_02_publication(self):
  link='https://tenchat.ru/media/6511723-pravila-izmenilis-poka-administratsiya-rassmatrivala-zayavleniye'
  title='Правила изменились, пока администрация рассматривала заявление.'
  verified={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-6"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[0]
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2027-01-02',first)
   self.assertIn('<b>'+verified[p]+'</b>',first)
 def test_zakon_2026_12_30_author_confirmed(self):
  link='https://zakon.ru/blog/2026/12/30/pozhertvovanie_v_2_mln_rublej_i_ugolovnoe_delo_pochemu_status_poterpevshego_ne_zamenyaet_dokazatelst'
  title='Пожертвование в 2 млн рублей и уголовное дело: почему статус потерпевшего не заменяет доказательства отсутствия воли'
  author_confirmed={'': 'Размещение подтверждено автором; открытый доступ независимо не проверен', 'en/': 'Placement confirmed by the author; public access not independently verified', 'zh/': '作者确认已发布；公开访问尚未独立核实', 'ar/': 'أكدت المؤلفة النشر؛ لم يُتحقق من الإتاحة العامة بصورة مستقلة'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   section=public.split('id="platform-5"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[3]
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2026-12-30',first)
   self.assertIn('<b>'+author_confirmed[p]+'</b>',first)
 def test_zakon_2026_12_31_author_links(self):
  publications=[
   ('https://zakon.ru/blog/2026/12/31/cena_moralnogo_vreda_i_sudebnye_rashody__kogda_ostavlenie_iska_bez_dvizheniya_prevraschaetsya_v_prep','Цена морального вреда и судебные расходы: когда оставление иска без движения превращается в препятствие к правосудию'),
   ('https://zakon.ru/blog/2026/12/31/pereveli_310_tysyach_rublej_po_prosbe_tretego_lica_pochemu_verhovnyj_sud_otkazal_vo_vzyskanii_neosno','Перевели 310 тысяч рублей по просьбе третьего лица. Почему Верховный Суд отказал во взыскании неосновательного обогащения?'),
  ]
  confirmed={'':'Ссылка подтверждена автором; открытый доступ независимо не проверен','en/':'Link confirmed by the author; public access not independently verified','zh/':'链接由作者确认；公开访问尚未独立核实','ar/':'أكدت المؤلفة الرابط؛ لم يُتحقق من الإتاحة العامة بصورة مستقلة'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  for link,_ in publications:
   self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-5"',1)[1].split('</section>',1)[0]
   items=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)
   self.assertGreaterEqual(len(items),4)
   for item,(link,title) in zip(items[1:3],publications):
    self.assertEqual(d.hrefs.count(link),1,(p,link))
    self.assertEqual(Doc(item).hrefs,[link])
    self.assertIn(title,item)
    self.assertIn('2026-12-31',item)
    self.assertIn('<b>'+confirmed[p]+'</b>',item)
 def test_zakon_2027_01_01_rss_confirmed(self):
  link='https://zakon.ru/blog/2027/01/01/zhaloba_podana_v_poslednij_den_no_vozvraschena_pochemu_pravo_na_povtornuyu_kassaciyu_ne_sohranyaet_s'
  title='Жалоба подана в последний день, но возвращена: почему право на повторную кассацию не сохраняет срок автоматически'
  confirmed={'':'Публикация подтверждена автором и RSS; прямой гостевой доступ не проверен','en/':'Publication confirmed by the author and RSS; direct guest access not verified','zh/':'作者及 RSS 已确认发布；尚未核实访客直接访问','ar/':'أكدت المؤلفة وتغذية RSS النشر؛ لم يُتحقق من وصول الزوار المباشر'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-5"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[0]
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2027-01-01',first)
   self.assertIn('<b>'+confirmed[p]+'</b>',first)
 def test_ok_2026_12_30_account_confirmed(self):
  link='https://ok.ru/profile/598086986004/statuses/159036630633748'
  title='Пуховик оказался неудобным: можно ли вернуть его после примерки?'
  account_confirmed={'': 'Размещение подтверждено в кабинете; открытый доступ не перепроверен', 'en/': 'Placement confirmed in the account; public access not rechecked', 'zh/': '账户内已确认发布；公开访问尚未复核', 'ar/': 'تم تأكيد النشر في الحساب؛ لم تُراجع الإتاحة العامة'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   section=public.split('id="platform-11"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[3]
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2026-12-30',first)
   self.assertIn('<b>'+account_confirmed[p]+'</b>',first)
 def test_ok_2026_12_31_account_confirmed(self):
  publications=[
   ('https://ok.ru/profile/598086986004/statuses/159040780307732','Платное лечение после ДТП: полис ОМС сам по себе не основание отказывать в возмещении расходов'),
   ('https://ok.ru/profile/598086986004/statuses/159040779062548','Суд подтвердил принятие наследства. Почему наследнице всё равно отказали в регистрации квартиры?'),
  ]
  confirmed={'':'Размещение подтверждено в кабинете; открытый доступ не перепроверен','en/':'Placement confirmed in the account; public access not rechecked','zh/':'账户内已确认发布；公开访问尚未复核','ar/':'تم تأكيد النشر في الحساب؛ لم تُراجع الإتاحة العامة'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  for link,_ in publications:
   self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-11"',1)[1].split('</section>',1)[0]
   items=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)
   self.assertGreaterEqual(len(items),4)
   for item,(link,title) in zip(items[1:3],publications):
    self.assertEqual(d.hrefs.count(link),1,(p,link))
    self.assertEqual(Doc(item).hrefs,[link])
    self.assertIn(title,item)
    self.assertIn('2026-12-31',item)
    self.assertIn('<b>'+confirmed[p]+'</b>',item)

 def test_ok_2027_01_01_publication(self):
  link='https://ok.ru/profile/598086986004/statuses/159042610990356'
  title='Квартиру забрали по решению суда. Заплатит ли государство компенсацию?'
  verified={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-11"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[0]
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2027-01-01',first)
   self.assertIn('<b>'+verified[p]+'</b>',first)
 def test_pro_bono_projects_separated(self):
  for p in PREFIXES:
   s=(ROOT/(p+SLUGS[2])).read_text();d=Doc(s)
   self.assertTrue({'public-results','delivered','future','recognition'}<=d.ids)
   self.assertIn('https://starikam.org/',d.hrefs)
   self.assertIn('/'+p+SLUGS[0]+'#upcoming',d.hrefs)
 def test_literary_platforms_2026_12_31_publications(self):
  publications=[
   ('platform-13','https://stihi.ru/2026/12/31/8934','Реестровая ошибка в границах участка почему нельзя'),
   ('platform-14','https://proza.ru/2026/12/31/2301','Годовая премия после увольнения'),
  ]
  confirmed={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  for _,link,_ in publications:
   self.assertEqual(required.count(link),1)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   for platform,link,title in publications:
    section=public.split('id="'+platform+'"',1)[1].split('</section>',1)[0]
    items=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)
    offset=2 if platform=='platform-14' else 1 if platform=='platform-13' else 0
    self.assertGreaterEqual(len(items),3+offset)
    self.assertEqual(d.hrefs.count(link),1,(p,link))
    self.assertEqual(Doc(items[offset]).hrefs,[link])
    self.assertIn(title,items[offset])
    self.assertIn('2026-12-31',items[offset])
    self.assertIn('<b>'+confirmed[p]+'</b>',items[offset])
    self.assertIn('2026-12-30',items[offset+1])
    self.assertIn('2026-12-29',items[offset+2])

 def test_proza_2027_01_01_publication(self):
  link='https://proza.ru/2027/01/01/2377'
  title='Слова на экране между свободой высказаться и право'
  verified={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  self.assertNotIn('https://proza.ru/2027/01/01/2373',required)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-14"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[1]
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2027-01-01',first)
   self.assertIn('<b>'+verified[p]+'</b>',first)

 def test_proza_2027_01_02_publication(self):
  link='https://proza.ru/2027/01/02/52'
  title='Две меры справедливости когда отменённое наказание'
  verified={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  self.assertNotIn('https://proza.ru/2027/01/01/2373',required)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-14"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[0]
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2027-01-02',first)
   self.assertIn('<b>'+verified[p]+'</b>',first)

 def test_stihi_2027_01_02_publication(self):
  link='https://stihi.ru/2027/01/02/228'
  title='Право, которого нет в графе'
  verified={'':'Открытая публикация подтверждена','en/':'Public publication verified','zh/':'公开出版已核实','ar/':'تم التحقق من النشر العام'}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  self.assertEqual(required.count(link),1)
  self.assertNotIn('https://stihi.ru/2027/01/02/216',required)
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   d=Doc(public)
   section=public.split('id="platform-13"',1)[1].split('</section>',1)[0]
   first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[0]
   self.assertEqual(d.hrefs.count(link),1,(p,link))
   self.assertEqual(Doc(first).hrefs,[link])
   self.assertIn(title,first)
   self.assertIn('2027-01-02',first)
   self.assertIn('<b>'+verified[p]+'</b>',first)

 def test_telegram_and_max_2027_01_02_publications(self):
  links=["https://t.me/fatima_rustamova_pravo/10","https://max.ru/channel_fatima_rustamova_pravo/AaLVj9iYJm0"]
  titles=["Страховка не покрыла весь ремонт после ДТП. С кого требовать разницу?","Мошенники оформили кредит от вашего имени. Обязательно ли обращаться в суд по адресу банка?"]
  status={"":"Публикация подтверждена в публичном канале; гостевой доступ не подтверждён","en/":"Publication confirmed in the public channel; guest access not verified","zh/":"已确认在公开频道发布；尚未核实访客访问","ar/":"تم تأكيد النشر في القناة العامة؛ لم يُتحقق من إتاحة الوصول للزوار"}
  required=json.loads((ROOT/'data/publication-catalog-required-urls.json').read_text())['urls']
  for p in PREFIXES:
   public=(ROOT/(p+SLUGS[1])).read_text()
   for platform,link,title in zip((16,17),links,titles):
    self.assertEqual(required.count(link),1)
    self.assertEqual(Doc(public).hrefs.count(link),1)
    section=public.split('id="platform-'+str(platform)+'"',1)[1].split('</section>',1)[0]
    first=re.findall(r'<li class="pubitem">.*?</li>',section,re.S)[0]
    self.assertEqual(Doc(first).hrefs,[link])
    self.assertIn(title,first)
    self.assertIn('2027-01-02',first)
    self.assertIn('<b>'+status[p]+'</b>',first)

if __name__=='__main__':unittest.main()
