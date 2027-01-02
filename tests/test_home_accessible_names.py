"""The homepage service controls preserve their visible speech-activation label."""
import json
import re
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class HomeAccessibleNames(unittest.TestCase):
    def test_service_controls_label_in_name(self):
        source = (ROOT / 'index.html').read_text()
        controls = re.findall(r'<button aria-haspopup="dialog" aria-label="([^"]+)" class="service-open" data-service="([^"]+)" type="button">(.*?)</button>', source, re.S)
        expected = dict(housing='Жилищные споры', family='Семейные споры', inheritance='Наследственные споры', arbitration='Арбитражные споры', land='Земельные споры', pension='Пенсионные споры', military='Военные споры и права семей военнослужащих')
        self.assertEqual(len(controls), 7)
        self.assertEqual(set(service for _,service,_ in controls), set(expected))
        for name, service, body in controls:
            # The decorative arrow is aria-hidden, not part of the spoken label.
            visible = re.sub(r'<span aria-hidden="true">.*?</span>', '', body).strip()
            self.assertEqual(visible, 'Посмотреть вопросы')
            self.assertEqual(name, visible + ': ' + expected[service])

    def test_homepage_webpage_description_from_visible_copy(self):
        source = (ROOT / 'index.html').read_text()
        m = re.search(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', source, re.S)
        graph = json.loads(m.group(1))['@graph']
        page, = [node for node in graph if node['@type'] == 'WebPage']
        description = page['description']
        self.assertEqual(description, 'Судебное представительство в Москве и Московской области: изучение материалов, подготовка правовой позиции и участие в заседаниях по гражданским и арбитражным делам.')
        self.assertEqual(source.count(description), 2) # one in public visible copy, one in JSON-LD
        self.assertFalse(any(node.get('@type')=='BreadcrumbList' for node in graph))

if __name__ == '__main__':
    unittest.main()
