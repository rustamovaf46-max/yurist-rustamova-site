"""Exercise the actual REG.RU verifier heredoc, entirely without network."""

import contextlib
from datetime import datetime, timedelta, timezone
import http.client
import io
import os
from pathlib import Path
import re
import shlex
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import textwrap
import unittest
import urllib.error
from unittest.mock import patch
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / '.github/workflows/check-reg-ru-sync.yml'
WORKFLOW_TEXT = WORKFLOW.read_text(encoding='utf-8')
BLOCK = textwrap.dedent(WORKFLOW_TEXT.split("python3 - <<'PY'\n", 1)[1].split('\n          PY', 1)[0])
BASE = 'https://xn--80aafwvmkbibjcl2m.xn--p1ai'
STATUS_ROUTE = '/zeus-sync-status.txt'
MAP_ROUTE = '/sitemap.xml'
ROUTES = ('/en/example.html', '/zh/example.html', '/ar/example.html')


def sitemap(routes):
    return ('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + ''.join(f'<url><loc>{BASE}{route}</loc></url>' for route in routes)
            + '</urlset>').encode()


def page(route):
    lang = route.split('/')[1]
    rtl = ' dir="rtl"' if lang == 'ar' else ''
    return (f'<html lang="{lang}"{rtl}><head><link rel="canonical" href="{BASE}{route}">'
            + ''.join(f'<link hreflang="{code}">' for code in ('ru', 'en', 'zh', 'ar'))
            + '</head></html>').encode()


def marker(hours_ago=0):
    stamp = (datetime.now(timezone.utc) - timedelta(hours=hours_ago)).isoformat()
    return f'published_at_utc={stamp}\nmultilingual_html_count=3\n'.encode()


class Response:
    def __init__(self, body, status=200, *, read_error=None, on_read=None):
        self.body, self.status = body, status
        self.read_error, self.on_read = read_error, on_read

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self):
        if self.on_read:
            self.on_read()
        if self.read_error:
            raise self.read_error
        return self.body


class FakeClock:
    def __init__(self):
        self.now = 0
        self.delays = []

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.delays.append(seconds)
        self.now += seconds


class FreshnessWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.requests = []
        self.clock = FakeClock()
        self.output = io.StringIO()
        self.summary = ''

    def run_verifier(self, *, expected=None, responses=None, overrides=None, root=None):
        expected = sitemap(ROUTES) if expected is None else expected
        responses = responses or {}
        defaults = {STATUS_ROUTE: marker(), MAP_ROUTE: expected,
                    **{route: page(route) for route in ROUTES}}
        defaults.update(overrides or {})

        def open_public(req, timeout):
            self.assertTrue(req.full_url.startswith(BASE + '/'))
            self.assertGreater(timeout, 0)
            self.assertLessEqual(timeout, 25)
            self.assertEqual(req.get_method(), 'GET')
            self.assertEqual(req.get_header('User-agent'), 'ZeusDeploymentVerifier/1.0')
            route = req.full_url[len(BASE):]
            self.requests.append(route)
            if responses.get(route):
                result = responses[route].pop(0)
                if isinstance(result, BaseException):
                    raise result
                return result
            if route in defaults:
                return Response(defaults[route])
            self.fail(f'unexpected live request: {route}')

        cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as tmp:
            temp = Path(tmp)
            if root is None:
                (temp / 'sitemap.xml').write_bytes(expected)
            summary_path = temp / 'summary'
            try:
                os.chdir(root or temp)
                with patch.dict(os.environ, {'GITHUB_STEP_SUMMARY': str(summary_path)}), \
                     patch('urllib.request.urlopen', open_public), \
                     patch('time.monotonic', self.clock.monotonic), \
                     patch('time.sleep', self.clock.sleep), \
                     contextlib.redirect_stdout(self.output):
                    exec(compile(BLOCK, str(WORKFLOW), 'exec'), {})
            finally:
                os.chdir(cwd)
                if summary_path.exists():
                    self.summary = summary_path.read_text()

    def assert_no_pass(self):
        self.assertNotIn('PASS: REG.RU', self.output.getvalue())

    def test_pull_requests_run_offline_tests_and_never_live_verifier(self):
        event = re.search(r'^  pull_request:\n(?P<body>(?:^    .*\n)+)', WORKFLOW_TEXT, re.M)
        self.assertIsNotNone(event)
        self.assertIn("- '.github/workflows/check-reg-ru-sync.yml'", event['body'])
        self.assertIn("- 'tests/test_reg_ru_freshness_workflow.py'", event['body'])
        self.assertIn('  schedule:', WORKFLOW_TEXT)
        self.assertIn('  workflow_dispatch:', WORKFLOW_TEXT)
        self.assertIn('  push:\n    branches: [main]', WORKFLOW_TEXT)
        offline = WORKFLOW_TEXT.split('  offline-tests:\n', 1)[1].split('  verify:\n', 1)[0]
        verify = WORKFLOW_TEXT.split('  verify:\n', 1)[1]
        self.assertIn("if: github.event_name == 'pull_request'", offline)
        self.assertIn('python3 -m unittest discover -s tests -p test_reg_ru_freshness_workflow.py -v', offline)
        self.assertNotIn('urlopen', offline)
        self.assertNotIn('Compare live sitemap', offline)
        self.assertIn("if: github.event_name != 'pull_request'", verify)
        self.assertIn('Compare live sitemap and deployment status', verify)

    @unittest.skipUnless(shutil.which('timeout'), 'requires GNU timeout on Ubuntu')
    def test_real_wall_cap_terminates_stalled_and_term_ignoring_processes(self):
        command = re.search(r'^          (timeout .+?) python3 - <<\'PY\'$', WORKFLOW_TEXT, re.M)
        self.assertIsNotNone(command)
        argv = shlex.split(command.group(1))
        self.assertEqual(argv, ['timeout', '--signal=TERM', '--kill-after=5s', '12m'])
        # Exercise the actual wrapper options with shorter durations; no network.
        # A regular sleeper receives SIGTERM. A process ignoring SIGTERM must be
        # terminated by the bounded SIGKILL fallback, not continue indefinitely.
        short = [argv[0], argv[1], '--kill-after=0.2s', '0.3s']
        for code, expected in (
            ('import time; time.sleep(5)', {124}),
            ('import signal,time; signal.signal(signal.SIGTERM,signal.SIG_IGN); time.sleep(5)', {137, -9}),
        ):
            with self.subTest(expected=expected):
                result = subprocess.run([*short, sys.executable, '-c', code],
                                        capture_output=True, timeout=3, check=False)
                self.assertIn(result.returncode, expected)

    def test_all_repository_multilingual_urls_are_checked_once(self):
        expected = (ROOT / 'sitemap.xml').read_bytes()
        urls = [e.text for e in ET.fromstring(expected).iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
        routes = [url[len(BASE):] for url in urls if any(x in url for x in ('/en/', '/zh/', '/ar/'))]
        pages = {}
        for route in routes:
            path = ROOT / route.lstrip('/')
            if route.endswith('/'):
                path /= 'index.html'
            pages[route] = path.read_bytes()
        self.assertGreaterEqual(len(routes), 360)
        self.run_verifier(expected=expected, overrides=pages, root=ROOT)
        self.assertEqual(self.requests, [STATUS_ROUTE, MAP_ROUTE, *routes])
        self.assertIn('PASS: REG.RU', self.output.getvalue())
        self.assertIn(f'{len(urls)} URLs', self.summary)
        self.assertEqual(self.clock.delays, [])

    def test_wrapped_reset_and_read_timeout_recover_with_only_target_retried(self):
        route = ROUTES[0]
        self.run_verifier(responses={route: [urllib.error.URLError(ConnectionResetError('reset')),
                                             Response(b'', read_error=TimeoutError('read timed out'))]})
        self.assertEqual(self.requests, [STATUS_ROUTE, MAP_ROUTE, route, route, route, *ROUTES[1:]])
        self.assertEqual(self.clock.delays, [1, 2])
        self.assertIn(f'{route}: transient network failure, attempt 1/3', self.output.getvalue())
        self.assertIn(f'{route}: transient network failure, attempt 2/3', self.output.getvalue())
        self.assertIn('PASS: REG.RU', self.output.getvalue())

    def test_other_retryable_read_failures_recover(self):
        for exc in (http.client.IncompleteRead(b'x', 10), http.client.RemoteDisconnected('eof'),
                    ssl.SSLEOFError('unexpected eof'), urllib.error.URLError(socket.gaierror(socket.EAI_AGAIN, 'again'))):
            with self.subTest(exc=exc):
                self.setUp()
                self.run_verifier(responses={MAP_ROUTE: [Response(b'', read_error=exc)]})
                self.assertEqual(self.requests, [STATUS_ROUTE, MAP_ROUTE, MAP_ROUTE, *ROUTES])
                self.assertEqual(self.clock.delays, [1])

    def test_retry_exhausted_does_not_pass(self):
        route = ROUTES[1]
        with self.assertRaisesRegex(RuntimeError, r'/zh/example.html: network failure after 3 attempts'):
            self.run_verifier(responses={route: [TimeoutError('slow')] * 3})
        self.assertEqual(self.requests, [STATUS_ROUTE, MAP_ROUTE, ROUTES[0], route, route, route])
        self.assertEqual(self.clock.delays, [1, 2])
        self.assert_no_pass()

    def test_http_and_certificate_errors_are_not_retried(self):
        for exc in (urllib.error.HTTPError(BASE + ROUTES[0], 404, 'not found', None, None),
                    urllib.error.HTTPError(BASE + ROUTES[0], 503, 'unavailable', None, None),
                    urllib.error.URLError(ssl.SSLCertVerificationError('bad cert')),
                    ssl.SSLCertVerificationError('bad cert'),
                    urllib.error.URLError(socket.gaierror(socket.EAI_NONAME, 'not found'))):
            with self.subTest(exc=exc):
                self.setUp()
                with self.assertRaises(type(exc)):
                    self.run_verifier(responses={ROUTES[0]: [exc]})
                self.assertEqual(self.requests, [STATUS_ROUTE, MAP_ROUTE, ROUTES[0]])
                self.assertEqual(self.clock.delays, [])
                self.assert_no_pass()

    def test_non_200_response_is_not_retried(self):
        with self.assertRaisesRegex(RuntimeError, 'HTTP 404'):
            self.run_verifier(responses={ROUTES[0]: [Response(b'', status=404)]})
        self.assertEqual(self.requests.count(ROUTES[0]), 1)
        self.assert_no_pass()

    def test_semantic_failures_remain_fatal_and_are_not_retried(self):
        route = ROUTES[-1]
        for old, new, diagnostic in ((b'rel="canonical"', b'rel="other"', 'Incorrect live canonical'),
                                      (b'lang="ar"', b'lang="xx"', 'Incorrect live language'),
                                      (b'dir="rtl"', b'dir="ltr"', 'Arabic page missing RTL'),
                                      (b'hreflang="zh"', b'hreflang="zz"', 'Missing live hreflang zh')):
            with self.subTest(diagnostic=diagnostic):
                self.setUp()
                with self.assertRaises(SystemExit) as failure:
                    self.run_verifier(overrides={route: page(route).replace(old, new)})
                self.assertEqual(failure.exception.code, 1)
                self.assertEqual(self.requests, [STATUS_ROUTE, MAP_ROUTE, *ROUTES])
                self.assertIn(diagnostic, self.output.getvalue())
                self.assert_no_pass()

    def test_stale_marker_and_sitemap_mismatch_remain_fatal(self):
        for overrides in ({STATUS_ROUTE: marker(hours_ago=7)}, {MAP_ROUTE: sitemap(ROUTES[:-1])},
                          {STATUS_ROUTE: b'multilingual_html_count=3\n'}):
            with self.subTest(overrides=overrides):
                self.setUp()
                with self.assertRaises(SystemExit) as failure:
                    self.run_verifier(overrides=overrides)
                self.assertEqual(failure.exception.code, 1)
                self.assertEqual(self.requests, [STATUS_ROUTE, MAP_ROUTE])
                self.assert_no_pass()

    def test_deadline_prevents_retry_and_fails(self):
        def nearly_out_of_time():
            self.clock.now = 719.5

        with self.assertRaisesRegex(RuntimeError, 'deadline exhausted after attempt 1'):
            self.run_verifier(responses={ROUTES[0]: [Response(b'', read_error=TimeoutError('late'),
                                                             on_read=nearly_out_of_time)]})
        self.assertEqual(self.requests, [STATUS_ROUTE, MAP_ROUTE, ROUTES[0]])
        self.assertEqual(self.clock.delays, [])
        self.assert_no_pass()

    def test_deadline_rejects_late_success(self):
        def time_up():
            self.clock.now = 721

        with self.assertRaisesRegex(RuntimeError, 'deadline exhausted while reading response'):
            self.run_verifier(responses={ROUTES[0]: [Response(page(ROUTES[0]), on_read=time_up)]})
        self.assertEqual(self.requests, [STATUS_ROUTE, MAP_ROUTE, ROUTES[0]])
        self.assert_no_pass()


if __name__ == '__main__':
    unittest.main()
