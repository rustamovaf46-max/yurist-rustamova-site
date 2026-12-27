"""Protect thematic illustrations already restored and audit every public sitemap page."""
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
from xml.etree import ElementTree as ET
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=spec_from_file_location("theme_audit",ROOT/"scripts/audit-thematic-images.py")
audit=module_from_spec(spec);spec.loader.exec_module(audit)

class ThematicImages(unittest.TestCase):
 def test_public_inventory(self):
  report=audit.inventory(ROOT)
  count=len(ET.parse(ROOT/"sitemap.xml").findall("./{*}url/{*}loc"))
  self.assertEqual(report["sitemap_pages"],count)
  self.assertEqual(report["pages"],count+report["supplemental_pages"])
  self.assertEqual(report["supplemental_pages"],6)
  self.assertEqual(report["technical_findings"],[])
  self.assertEqual(report["missing"],{}, "Every public content page needs relevant body imagery, including context-appropriate portraits.")
 def test_restored_families_have_local_images_in_every_language(self):
  required={
   'obyazatelnaya-dolya-v-nasledstve','nasledstvennaya-transmissiya-naslednik-umer',
   'servitut-dlya-prohoda-cherez-sosedniy-uchastok','samovolnaya-rekonstruktsiya-chastnogo-doma-cherez-sud',
   'kompensatsiya-zouit-ogranichenie-zemelnogo-uchastka-2026','uchastok-zona-podtopleniya-krt-stroitelstvo-2026',
   'poryadok-polzovaniya-kvartiroy','samovolnaya-pereplanirovka-kvartiry-cherez-sud',
   'vselenie-v-kvartiru-cherez-sud','opredelenie-mesta-zhitelstva-rebenka-cherez-sud',
   'kurenie-na-obshchey-kuhne-kompensatsiya-vs'}
  required.update({
   'advokatskaya-monopoliya-predlozheniya-rustamovoy',
   'assotsiatsiya-yuristov-rossii-besplatnaya-yuridicheskaya-pomoshch',
   'beregovaya-polosa-uchastok-dobrosovestnyy-pokupatel-vs-2026',
   'dop-repeated-sudebnaya-ekspertiza-gpk-apk-2026',
   'elektronnye-dokazatelstva-perepiska-v-sude-2026',
   'esv-seme-pogibshego-sotrudnika-mvd-sud-2026',
   'gosprogramma-yustitsiya-chto-izmenilos-s-2024-goda',
   'igor-krasnov-kassatsiya-mirovyh-sudey-2026',
   'intellektualnoe-volonterstvo-aiv-fpa-pomoshch',
   'ks-ozelenenie-kompensatsiya-68-p-2026',
   'obespechenie-dokazatelstv-do-suda-notarius-gpk',
   'otsrochka-umenshenie-gosposhliny-sud-2026',
   'otvod-sudi-grazhdanskiy-protsess-gpk-rf-2026',
   'plenuma-vs-rf-rukovodyashchie-razyasneniya-3-fkz-2026',
   'poryadok-obshcheniya-s-rebenkom-posle-razvoda',
   'povtornaya-ekspertiza-stoimosti-zemelnogo-uchastka-vs-2026',
   'razdel-kreditov-i-dolgov-suprugov',
   'reforma-gpk-apk-2026-sudebnye-rashody',
   'snos-zdaniya-pravo-na-zemlyu-verhovnyy-sud-2026',
   'vosstanovlenie-sroka-apellyatsii-gpk-2026',
   'vremennyy-poryadok-obshcheniya-s-rebenkom-do-resheniya-suda-2026',
   'vs-mezhtarifnaya-raznitsa-149-pek26',
   'vstrechnyy-isk-gpk-rf-usloviya-prinyatiya-2026',
   'vykup-polya-bez-torgov-308-es26-8265',
   'vykup-zemelnogo-uchastka-pod-zdaniem-bez-torgov',
   'vyselenie-byvshego-supruga-iz-kvartiry',
   'vzyskanie-ubytkov-s-direktora-ooo',
   'zachet-neustoyki-v-oplatu-rabot-srok-davnosti',
   'zaochnoe-reshenie-ne-polucheno-vosstanovlenie-sroka-vs-2026',
   'zevs-avtonomnyy-ii-upravlyayushchiy-biznesom',
   'zhaloba-biznes-ombudsmenu-78-fz-2026',
  })
  self.assertGreaterEqual(len(required),42)
  for slug in sorted(required):
   rel=f'assets/theme-{slug}.svg'
   tree=ET.parse(ROOT/rel);self.assertEqual(tree.getroot().get('viewBox'),'0 0 1200 630')
   self.assertFalse(any(n.tag.endswith('}script') for n in tree.getroot().iter()),(slug,'script not allowed'))
   alts=[]
   for pref in ('','en/','zh/','ar/'):
    doc=audit.BodyImages((ROOT/(pref+slug+'.html')).read_text())
    found=[a for a in doc.images if a.get('src')=='/'+rel]
    self.assertEqual(len(found),1,(pref,slug))
    self.assertEqual((found[0].get('width'),found[0].get('height')),('1200','630'))
    self.assertTrue(found[0].get('alt','').strip())
    alts.append(found[0]['alt'])
   self.assertEqual(len(set(alts)),4,(slug,'localized alt'))
 def test_court_cards_are_schematic_and_repeat_recorded_facts(self):
  import json
  records=json.loads((ROOT/'data/courts-moscow-mo-2026.json').read_text())['records']
  self.assertEqual(len(records),98)
  for record in records:
   slug=record['slug'].removesuffix('.html')
   file=ROOT/f'assets/court-guide-{slug}.svg'
   tree=ET.parse(file)
   words=' '.join((n.text or '').strip() for n in tree.getroot().iter() if n.tag.endswith('}text'))
   self.assertIn(record['name'],words)
   self.assertIn(record['region'],words)
   self.assertIn(' '.join(record['address'].split()),words)
   self.assertIn('29.11.2026',words)
   self.assertIn('Схема, не фотография',words)
   doc=audit.BodyImages((ROOT/record['slug']).read_text())
   matching=[a for a in doc.images if a.get('src')==f'/assets/court-guide-{slug}.svg']
   self.assertEqual(len(matching),1,slug)
   self.assertIn('не фотография',matching[0]['alt'])
   self.assertEqual((matching[0]['width'],matching[0]['height']),('1200','630'))
if __name__=='__main__':unittest.main()
