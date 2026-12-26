"""Render local candidate without calling the remote website or third-party assets."""
import argparse
import contextlib
import importlib.util
import functools
import http.server
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('owner_identity',ROOT/'scripts/install-owner-identity.py')
identity=importlib.util.module_from_spec(spec);spec.loader.exec_module(identity)
class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def main():
    p=argparse.ArgumentParser();p.add_argument('--chromium');a=p.parse_args()
    handler=functools.partial(QuietHandler,directory=str(ROOT))
    with http.server.ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base=f'http://127.0.0.1:{server.server_port}'
        paths=['index.html','predstavitelstvo-v-sude-moskva.html','kontakty.html','stoimost-sudebnogo-predstavitelstva-moskva.html','sudebnaya-praktika-i-obraztsy.html','sudebnyy-yurist-goroda-moskovskoy-oblasti.html','sudebnyy-yurist-moskva-stantsii-metro.html','publikatsii-i-nauchnye-raboty.html','sud-msk-babushkinskiy-court.html','bankrotstvo-grazhdanina-garantii-spisaniya-dolgov-2026.html']
        paths.extend(f'{lang}/{slug}' for lang in ('en','zh','ar') for slug in ('index.html','predstavitelstvo-v-sude-moskva.html','kontakty.html','stoimost-sudebnogo-predstavitelstva-moskva.html','publikatsii-i-nauchnye-raboty.html','bankrotstvo-grazhdanina-garantii-spisaniya-dolgov-2026.html'))
        failures=[];total=0
        with sync_playwright() as pw:
            kw={'headless':True,'args':['--no-sandbox']};
            if a.chromium:kw['executable_path']=a.chromium
            browser=pw.chromium.launch(**kw)
            for width in (320,360,390,768,1024,1440):
                ctx=browser.new_context(viewport={'width':width,'height':880},device_scale_factor=1)
                ctx.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
                page=ctx.new_page()
                for path in (identity.site_pages() if width==360 else paths):
                    total+=1
                    try:
                        resp=page.goto(base+'/'+path,wait_until='load',timeout=20000)
                        page.evaluate('''() => document.fonts.ready.then(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))))''')
                    except PlaywrightTimeout:
                        failures.append((path,width,'navigation timeout'));continue
                    if not resp or resp.status!=200:failures.append((path,width,'HTTP',resp.status if resp else None));continue
                    result=page.evaluate('''() => {
                      let s=document.querySelector('.site-owner-signature');
                      if(!s)return {missing:true};
                      let selected=[...s.querySelectorAll('a'),...document.querySelectorAll('.owner-full-practice-links a')];
                      let controls=[...document.querySelectorAll('.hero-actions>a,.actions>a,.cta-panel>a,.cta>a.btn,.direct-contact-actions>a,.sectionlinks>a,.mobile-bottom>a,.mobile-contact>a,.floating-contact>a,.mobile-nav>a,.contact-ways>summary,.contact-ways-links li a,.filter,.service-open,.menu-toggle')].filter(e=>{let b=e.getBoundingClientRect();return b.width>0&&b.height>0});
                      let invalid=[...new Set([...selected,...controls])].filter(x=>{let b=x.getBoundingClientRect();return b.width<1||b.height<43||b.left<-1||b.right>innerWidth+1||x.scrollWidth>x.clientWidth+2}).map(x=>({text:x.textContent,rect:x.getBoundingClientRect().toJSON(),client:x.clientWidth,scroll:x.scrollWidth}));
                      let b=s.getBoundingClientRect();return {size:document.querySelectorAll('.site-owner-signature').length,reg:s.querySelectorAll('.site-owner-regalia li').length,links:s.querySelectorAll('.owner-practice-links a').length,rect:b.toJSON(),direction:getComputedStyle(s).direction,body:document.documentElement.scrollWidth,invalid};
                    }''')
                    if result.get('missing') or result['size']!=1 or result['reg']!=3 or result['links']!=9 or result['rect']['left']<-1 or result['rect']['right']>width+1 or result['body']>width+2 or result['invalid'] or (path.startswith('ar/') and result['direction']!='rtl'):
                        failures.append((path,width,result))
                    # Hamburger menu is normally hidden: test its open state on the home page.
                    if path=='index.html':
                        menu=page.locator('.menu-toggle');nav=page.locator('#mobile-nav')
                        if menu.count()==1 and menu.is_visible() and nav.count()==1 and not nav.is_visible():
                            menu.click();page.evaluate('''() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))''')
                            check=page.evaluate('''() => {let n=document.querySelector('#mobile-nav');let r=n.getBoundingClientRect();return {shown:!n.hidden,body:document.documentElement.scrollWidth,left:r.left,right:r.right,links:[...n.querySelectorAll('a')].filter(a=>{let b=a.getBoundingClientRect();return b.height<43||b.left<-1||b.right>innerWidth+1}).length}}''')
                            if not check['shown'] or check['body']>width+2 or check['left']<-1 or check['right']>width+1 or check['links']:
                                failures.append((path,width,'expanded mobile nav',check))
                ctx.close()
            browser.close()
        print(f'Local Chromium: {total} page/viewport checks; errors: {len(failures)}')
        for f in failures[:25]:print(f)
        if failures:raise SystemExit(1)
        server.shutdown();thread.join()
if __name__=='__main__':main()
