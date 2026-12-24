"""Render and traverse the actual professional sections from the site's local entry points.

This test never loads the production website or any external URLs, never grants
analytics consent, and submits no forms. It is intentionally limited to the
candidate checkout used in the existing browser-regression CI workflow.
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SLUGS = ('professionalnye-meropriyatiya.html', 'publikatsii-i-nauchnye-raboty.html',
         'bezvozmezdnaya-pomoshch-i-sotrudnichestvo.html')
PREFIXES = ('', 'en/', 'zh/', 'ar/')
WIDTHS = (320, 375, 1440)
ARTIFACT = ROOT / 'professional-sections-browser-artifacts'

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=str(ROOT)))
Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}'


def reject_analytics(page):
    reject = page.locator('[data-analytics-reject]')
    if reject.count() and reject.first.is_visible():
        reject.first.click()


def bounds(page, width, path, stage):
    values = page.evaluate('''() => ({ doc: document.documentElement.scrollWidth,
      body: document.body.scrollWidth, viewport: window.innerWidth })''')
    assert values['viewport'] == width, (path, stage, values, width)
    assert max(values['doc'], values['body']) <= width + 1, (path, stage, values)


def visible_link(locator):
    for i in range(locator.count()):
        item = locator.nth(i)
        if item.is_visible():
            return item
    raise AssertionError('No rendered entry-point link to requested section')


def screenshot(page, filename):
    ARTIFACT.mkdir(exist_ok=True)
    page.screenshot(path=str(ARTIFACT / filename), animations='disabled')


try:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--no-sandbox'])
        tested = 0
        for width in WIDTHS:
            for prefix in PREFIXES:
                context = browser.new_context(viewport={'width': width, 'height': 820}, device_scale_factor=1)
                foreign, errors = [], []
                def route(r):
                    if r.request.url.startswith(base + '/'):
                        r.continue_()
                    else:
                        foreign.append(r.request.url)
                        r.abort()
                context.route('**/*', route)
                page = context.new_page()
                page.on('pageerror', lambda e: errors.append(str(e)))
                for slug in SLUGS:
                    path = '/' + prefix + slug
                    page.goto(base + '/' + prefix, wait_until='domcontentloaded')
                    reject_analytics(page)
                    if not prefix and width < 1000:
                        page.locator('.menu-toggle').click()
                        menu = page.locator('#mobile-nav')
                        assert menu.is_visible(), (width, 'home mobile menu not open')
                        link = visible_link(menu.locator(f'a[href="{path}"]'))
                    else:
                        link = visible_link(page.locator(f'a[href="{path}"]'))
                    # No candidate page may depend on production or outside resources.
                    page.wait_for_load_state('networkidle')
                    foreign.clear(); errors.clear()
                    with page.expect_navigation(wait_until='domcontentloaded'):
                        link.click()
                    assert page.url == base + path, (width, path, page.url)
                    reject_analytics(page)
                    page.wait_for_load_state('networkidle')
                    assert page.locator('h1').count() == 1 and page.locator('h1').is_visible(), (width, path)
                    assert page.locator('main').is_visible(), (width, path)
                    assert page.locator('html').get_attribute('lang') == (prefix.rstrip('/') or 'ru'), (width, path)
                    if prefix == 'ar/':
                        assert page.locator('html').get_attribute('dir') == 'rtl'
                    bounds(page, width, path, 'initial view')
                    for other in SLUGS:
                        if other != slug:
                            assert page.locator(f'header a[href="/{prefix}{other}"]').is_visible(), (width,path,other)
                    assert page.locator('a[href^="tel:"]').count() >= 1, (width,path)
                    if slug == SLUGS[1]:
                        assert page.locator('.pubitem').count() == 108, (width,path)
                        for archive in page.locator('main details').all():
                            archive.locator('summary').click()
                            assert archive.get_attribute('open') is not None, (width,path)
                        bounds(page, width, path, 'opened historical citations')
                    elif slug == SLUGS[2]:
                        assert page.locator('#delivered article').count() == 3, (width,path)
                    else:
                        assert page.locator('#upcoming article').count() >= 1 and page.locator('#completed article').count() >= 1, (width,path)
                    assert not foreign, (width,path,'unexpected remote request',foreign)
                    assert not errors, (width,path,'page errors',errors)
                    if width in (320,375) and (not prefix or prefix=='ar/'):
                        page.evaluate('window.scrollTo(0,0)')
                        screenshot(page, f'{width}-{prefix.rstrip("/") or "ru"}-{slug.removesuffix(".html")}.png')
                    print('Professional sections browser PASS:', width, prefix or 'ru/', slug, flush=True)
                    tested += 1
                context.close()
        browser.close()
        assert tested == len(WIDTHS)*len(PREFIXES)*len(SLUGS)
        print('Professional sections browser PASS:', tested, 'page/viewport combinations; entry, navigation, overflow, archives, no foreign requests.')
finally:
    server.shutdown()
