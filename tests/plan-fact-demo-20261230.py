import pathlib, threading, subprocess, re
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path.cwd()
BASE='8c670e4abdfac86aec0df2a8a3793c2b5a2860cb'
# Existing page's outbound hrefs and prices must still be present.
old=subprocess.check_output(['git','show',BASE+':index.html'],text=True)
new=(ROOT/'index.html').read_text()
old_targets=re.findall(r'href="(https://[^"]+)"',old)
for target in set(old_targets): assert new.count('href="'+target+'"')>=old.count('href="'+target+'"'),target
for price in ['200 000 ₽','20 000 ₽','15 000 ₽','2 000 ₽']: assert price in old and price in new,price
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)+'/'
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome',args=['--no-sandbox'])
    for w,h in [(1440,900),(390,844),(320,700)]:
        c=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500)
        page=c.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        c.route('**/*',lambda route:route.continue_() if route.request.url.startswith(url) else route.abort())
        page.goto(url,wait_until='load')
        page.get_by_role('link',name='Посмотреть пример план-факт прямо на сайте ↓').click()
        assert page.evaluate('location.hash')=='#plan-fact-demo'
        demo=page.locator('#plan-fact-demo');assert demo.is_visible()
        text=demo.inner_text()
        for x in ['Учебный пример','60 м²','40 м²','−20 м²','67%','Причина','Ответственный','14:00','17:00','не реальный клиентский кейс']:
            assert x.casefold() in text.casefold(),x
        assert demo.get_by_role('progressbar').get_attribute('aria-valuenow')=='67'
        assert 40-60==-20 and round(100*40/60)==67
        cta=demo.get_by_role('link',name='Разобрать свой объект · бесплатная диагностика')
        assert cta.get_attribute('href')=='https://t.me/smu_erp_diag_bot?start=site'
        assert cta.bounding_box()['height']>=44
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+2'),(w,page.evaluate('document.documentElement.scrollWidth'))
        assert not errors,errors
        print(w,'PASS anchor, synthetic plan/fact, progress, owner/deadline, CTA, prices and existing targets; no overflow',flush=True)
        c.close()
    b.close()
