"""Exercise actual workflow inline validators against repository HTML; no network."""
import contextlib
import io
import os
import textwrap
import unittest
from pathlib import Path
from urllib.parse import urlparse
from unittest.mock import patch
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / '.github/workflows/verify-articles-live.yml'
BLOCKS = [textwrap.dedent(part.split('\n          PY',1)[0]) for part in
          WORKFLOW.read_text(encoding='utf-8').split("python3 - <<'PY'\n")[1:]]
BASE = 'https://xn--80aafwvmkbibjcl2m.xn--p1ai'

class Response:
    def __init__(self, url, body):
        self.url = url
        self.body = body
        self.status = 200
        self.headers = {'Content-Type': 'text/html; charset=utf-8'}
    def __enter__(self): return self
    def __exit__(self, *_): return False
    def read(self): return self.body

class LiveWorkflow(unittest.TestCase):
    def setUp(self):
        self.cwd = Path.cwd()
        os.chdir(ROOT)
        self.addCleanup(os.chdir, self.cwd)

    def test_source_validator_reads_all_locale_index_files(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            exec(compile(BLOCKS[0], str(WORKFLOW), 'exec'), {})
        rows = out.getvalue()
        expected = sum(1 for loc in ET.parse(ROOT / 'sitemap.xml').getroot().iter()
                       if loc.tag.endswith('loc') and loc.text)
        self.assertEqual(rows.count('CONTACT SOURCE PASS:'), expected)
        for lang in ('en','zh','ar'):
            self.assertIn(f'CONTACT SOURCE PASS: {lang}/index.html', rows)

    def test_live_validator_fetches_canonical_roots_and_checks_actual_bytes(self):
        requests = []
        def open_public(req, timeout):
            route = urlparse(req.full_url).path
            self.assertEqual(urlparse(req.full_url).netloc, urlparse(BASE).netloc)
            requests.append(route)
            name = route.lstrip('/') or 'index.html'
            if name in ('en/','zh/','ar/'):
                name += 'index.html'
            return Response(req.full_url, Path(name).read_bytes())
        with patch('urllib.request.urlopen', open_public), contextlib.redirect_stdout(io.StringIO()) as out:
            exec(compile(BLOCKS[1], str(WORKFLOW), 'exec'), {})
        for lang in ('en','zh','ar'):
            self.assertEqual(requests.count(f'/{lang}/'), 1)
            self.assertNotIn(f'/{lang}/index.html', requests)
            self.assertIn(f'PASS: {BASE}/{lang}/ HTTP 200, exact GitHub HTML', out.getvalue())
        self.assertIn('VERIFIED:', out.getvalue())

if __name__ == '__main__': unittest.main()
