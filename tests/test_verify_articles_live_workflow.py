"""Exercise actual workflow inline validators against repository HTML; no network."""
import contextlib
import io
import os
import textwrap
import tempfile
from datetime import datetime, timezone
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

    def run_catalogue_history(self, *, marker_age=100, latest_age=50,
                              marker_source="rustamovaf46-max/yurist-rustamova-site/main",
                              marker_security="yes", unknown=False, bad_page=None,
                              marker_time_override=None, history_present=True):
        names = {prefix + 'publikatsii-i-nauchnye-raboty.html'
                 for prefix in ('', 'en/', 'zh/', 'ar/')}
        now = 1800000000
        marker_time = marker_time_override or datetime.fromtimestamp(
            now - marker_age, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        marker = (f'published_at_utc={marker_time}\ngithub_source={marker_source}\n'
                  f'security_headers_verified={marker_security}\n').encode()
        # This is deliberately older than the immediately preceding source version:
        # only the first-parent revision at the marker may be accepted.
        old = {name: Path(name).read_bytes() + b'<!-- exact deployed ancestor -->' for name in names}
        if bad_page:
            filename = 'ar/publikatsii-i-nauchnye-raboty.html'
            if bad_page == 'noindex':
                old[filename] = old[filename].replace(
                    b'</head>', b'<meta name="robots" content="noindex"></head>', 1)
            elif bad_page == 'h1':
                old[filename] = old[filename].replace(b'<h1>', b'<h2>').replace(b'</h1>', b'</h2>')
            elif bad_page == 'phone':
                old[filename] = old[filename].replace(b'tel:+79099282398', b'tel:+79099282399')
            else:
                raise ValueError(bad_page)
        requests = []
        def open_public(req, timeout):
            route = urlparse(req.full_url).path
            requests.append(route)
            name = route.lstrip('/') or 'index.html'
            if name in ('en/', 'zh/', 'ar/'):
                name += 'index.html'
            if name == 'zeus-sync-status.txt':
                return Response(req.full_url, marker)
            if name in names:
                return Response(req.full_url, old[name] + (b'<!-- unrelated bytes -->' if unknown else b''))
            return Response(req.full_url, Path(name).read_bytes())

        def git_version(args, **kwargs):
            self.assertEqual(args[0], 'git')
            name = args[-1]
            if args[1] == 'log':
                self.assertIn('--first-parent', args)
                self.assertIn(name, names)
                if '--format=%ct' in args:
                    return str(now - latest_age) + '\n'
                self.assertIn(f'--before={datetime.fromtimestamp(now-marker_age, timezone.utc).isoformat()}', args)
                self.assertIn('--format=%H', args)
                return 'known-ancestor\n' if history_present else ''
            self.assertEqual(args[1], 'show')
            version, filename = name.split(':', 1)
            self.assertEqual(version, 'known-ancestor')
            self.assertIn(filename, names)
            return old[filename]

        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {'GITHUB_STEP_SUMMARY': td+'/summary'}), \
             patch('urllib.request.urlopen', open_public), patch('subprocess.check_output', git_version), \
             patch('time.time', return_value=now), contextlib.redirect_stdout(io.StringIO()) as out:
            exec(compile(BLOCKS[1], str(WORKFLOW), 'exec'), {})
            summary = Path(td+'/summary').read_text()
        return requests, out.getvalue(), summary

    def test_all_four_catalogues_accept_only_exact_marker_ancestor_and_continue(self):
        requests, out, summary = self.run_catalogue_history()
        self.assertEqual(out.count('known deployed HTML; new version pending'), 4)
        self.assertEqual(summary.count('ожидается выкладка (pending)'), 4)
        self.assertIn('PUBLICATION CATALOGS PENDING:', out)
        self.assertNotIn('VERIFIED:', out)
        self.assertIn('/zh/zhilishchnye-spory-yurist-moskva.html', requests)
        self.assertIn('This checks technical accessibility', out)

    def test_unknown_or_stale_catalogue_cannot_be_pending(self):
        cases = (
            {'unknown': True},
            {'marker_age': 7200},
            {'latest_age': 7200},
            {'marker_age': 10, 'latest_age': 50}, # Marker newer than the change.
            {'marker_age': 50, 'latest_age': 50}, # Marker exactly at latest change.
            {'marker_age': -1}, # Future marker.
            {'latest_age': -1}, # Future source change.
            {'history_present': False}, # No known deployed first-parent ancestor.
            {'marker_source': 'untrusted/repo/main'},
            {'marker_security': 'no'},
        )
        for params in cases:
            with self.subTest(params=params), self.assertRaisesRegex(RuntimeError, r'на REG.RU отличается от GitHub main'):
                self.run_catalogue_history(**params)

    def test_pending_boundary_is_strictly_less_than_two_hours(self):
        _, out, _ = self.run_catalogue_history(marker_age=7199, latest_age=7198)
        self.assertIn('PUBLICATION CATALOGS PENDING:', out)

    def test_marker_time_requires_utc_z_format(self):
        for marker_time_override in ('2027-01-15T07:58:20', '2027-01-15T10:58:20+03:00'):
            with self.subTest(marker_time=marker_time_override), self.assertRaises(ValueError):
                self.run_catalogue_history(marker_time_override=marker_time_override)

    def test_exact_older_catalogue_still_checks_h1_noindex_and_phone(self):
        for bad_page, message in (('noindex', 'No H1 or noindex'),
                                  ('h1', 'No H1 or noindex'),
                                  ('phone', 'телефонная ссылка')):
            with self.subTest(bad_page=bad_page), self.assertRaisesRegex(RuntimeError, message):
                self.run_catalogue_history(bad_page=bad_page)

if __name__ == '__main__': unittest.main()
