from pathlib import Path
import threading, http.server, socketserver, json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self,*args,**kw):super().__init__(*args,directory=str(ROOT),**kw)
    def log_message(self,*a):pass
server=socketserver.ThreadingTCPServer(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
base='http://127.0.0.1:'+str(server.server_address[1])
pages=['/','/predstavitelstvo-v-sude-moskva.html','/semeynye-spory-yurist-moskva.html','/zhilishchnye-spory-yurist-moskva.html','/nasledstvennye-spory-yurist-moskva.html','/arbitrazhnye-spory-yurist-moskva.html','/zemelnye-spory-yurist-moskva.html','/pensionnye-spory-sfr-sud-moskva.html','/voennye-spory-vyplaty-semyam-moskva.html']
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,args=['--no-sandbox'])
    tested=0
    for width in [280,320,390,768,1024,1440]:
        for path in pages:
            page=browser.new_page(viewport={'width':width,'height':720})
            errors=[]; foreign=[]; page.on('pageerror',lambda e:errors.append(str(e)))
            def route(r):
                if r.request.url.startswith(base+'/'):r.continue_()
                else: foreign.append(r.request.url);r.abort()
            page.route('**/*',route)
            page.goto(base+path,wait_until='domcontentloaded')
            page.locator('.intake-start').wait_for()
            reject=page.locator('[data-analytics-reject]')
            if reject.is_visible():reject.click()
            assert page.locator('.intake-start').count()==1,(width,path)
            assert page.locator('a[href^="tel:"]').count()>0 and page.locator('a[href^="https://max.ru/"]').count()>0
            start=page.locator('.intake-start');start.click()
            d=page.locator('#intake-assistant-dialog')
            assert d.is_visible(),(width,path)
            bb=d.bounding_box()
            assert bb['x']>=-1 and bb['x']+bb['width']<=width+1 and bb['y']>=-1 and bb['y']+bb['height']<=721,(width,path,bb)
            assert page.evaluate('document.querySelector("#intake-assistant-dialog").scrollWidth <= document.querySelector("#intake-assistant-dialog").clientWidth+1'),(width,path,'dialog horizontal overflow')
            assert page.locator('.intake-close').evaluate('(e)=>e===document.activeElement')
            page.keyboard.press('Escape');assert not d.is_visible();assert start.evaluate('(e)=>e===document.activeElement')
            assert not foreign,(width,path,foreign)
            assert not errors,(width,path,errors)
            page.close();tested+=1
    print('Browser responsive/open/esc/focus/direct-contact/no-network:',tested,'page/viewport combinations PASS')
    page=browser.new_page(viewport={'width':390,'height':780})
    seen=[];page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') else (seen.append(r.request.url),r.abort()))
    page.goto(base+'/',wait_until='domcontentloaded');page.locator('[data-analytics-reject]').click();page.locator('.intake-start').click()
    answer=page.locator('.intake-answer');q=page.locator('#intake-query')
    cases=[('Заседание завтра','не гарантирует'),('Вы точно выиграете?','не гарантируется'),('Бесплатная консультация','не оказывается'),('Защита обвиняемого','не осуществляет'),('Паспорт 123456789','не вводите'),('<img src=x onerror=alert(1)>','не вводите'),('Хочу пиццу','не умею'),('Сколько стоит','50 000'),('Наследственное дело в Москве','Наследственные споры'),('Пенсионный спор','Пенсионные споры')]
    for query,match in cases:
        q.fill(query);q.press('Enter');assert match.lower() in answer.inner_text().lower(),(query,answer.inner_text());assert q.input_value()==''
        assert page.locator('#intake-assistant-dialog a[href^="https://max.ru/"]').count()==0,query
        if 'обвиняемого' in query:page.get_by_role('button',name='Начать заново',exact=True).first.click()
    page.get_by_role('button',name='Дело в суде',exact=True).click()
    assert '50 000' in answer.inner_text()
    assert page.locator('#intake-assistant-dialog a[href^="https://max.ru/"]').count()==0
    page.get_by_role('button',name='Пока только узнаю',exact=True).click()
    assert 'Никакой заявки не создано' in answer.inner_text()
    assert page.locator('#intake-assistant-dialog a[href^="https://max.ru/"]').count()==0
    page.get_by_role('button',name='Обсудить представительство',exact=True).click()
    page.get_by_role('button',name='Да, готов(а) обсудить от 50 000 ₽ за инстанцию',exact=True).click()
    assert page.locator('#intake-assistant-dialog a[href^="https://max.ru/"]').count()==1
    assert page.locator('#intake-assistant-dialog a[href^="tel:"]').count()==1
    assert 'Пенсионные споры' in page.locator('.intake-draft').inner_text()
    assert 'Дело уже рассматривается' in page.locator('.intake-draft').inner_text()
    assert not seen,seen
    page.reload(wait_until='domcontentloaded');assert not page.locator('#intake-assistant-dialog').is_visible();page.locator('.intake-start').click()
    assert 'Здравствуйте' in page.locator('.intake-answer').inner_text();assert page.locator('#intake-query').input_value()==''
    page.locator('.intake-close').click();page.close()
    print('Browser dialogue, sanitization, paid-intent gate, no foreign request, no persisted text PASS')
    page=browser.new_page(java_script_enabled=False)
    page.goto(base+'/',wait_until='domcontentloaded');assert page.locator('.intake-start').count()==0
    assert page.locator('a[href^="tel:"]').count()>0 and page.locator('a[href^="https://max.ru/"]').count()>0
    page.close();browser.close()
    print('No JS fallback existing direct contacts PASS')
server.shutdown()
