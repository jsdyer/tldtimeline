"""Exercise a built project page offline, including fragment links and CSV export."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import csv
import os
import re
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1]

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def exercise(browser,base,width):
    page=browser.new_page(viewport={'width':width,'height':900},locale='en-CA',accept_downloads=True)
    errors=[]
    page.on('pageerror',lambda exc:errors.append(str(exc)))
    page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base) else route.fulfill(body='',content_type='text/javascript'))
    page.set_default_timeout(10000)
    app=base+'tldtimeline/'
    page.goto(app+'#left=quebec&right=xyz&month=2014-04')
    expect(page.locator('#difference')).to_contain_text('56 days apart')
    expect(page.locator('#volume')).to_have_text('58')
    def fits():
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
        assert not errors,errors
    fits()
    page.screenshot(path=f'browser-checks/compare-{width}.png')
    if width==1280:page.screenshot(path='browser-checks/homepage.png',full_page=True)
    page.click('#cardA button')
    page.click('#peak')
    expect(page.locator('#volume')).to_have_text('78')
    expect(page.locator('#selectedMonth')).to_have_text('Jul 2016')
    page.locator('#wave').scroll_into_view_if_needed()
    page.screenshot(path=f'browser-checks/wave-{width}.png')
    page.click('#play')
    expect(page.locator('#play')).to_have_attribute('aria-pressed','true')
    page.click('#play')
    page.click('#start')
    expect(page.locator('#volume')).to_have_text('4')
    fits()
    page.click('#cloud button')
    expect(page.locator('#cardA .spelling')).to_contain_text('xn--')
    page.fill('#inputA','https://coolcode.ca/test/?name=.abc')
    page.click('#pickA button')
    page.fill('#inputB','COM')
    page.click('#pickB button')
    expect(page.locator('#cardA h3')).to_have_text('.ca')
    expect(page.locator('#difference')).to_contain_text('WHOIS')
    expect(page.locator('#historyA')).to_contain_text('upei.ca')
    assert 'coolcode.ca/test' not in page.get_attribute('#permalink','href')
    page.click("#cardA button")
    expect(page.locator("#selectedMonth")).to_have_text("1987")
    expect(page.locator("#volume")).to_have_text("10")
    expect(page.locator("#permalink")).to_have_attribute("href",re.compile(".*year=1987.*"))
    page.fill('#inputA','not-a-valid-thing-98765')
    page.click('#pickA button')
    expect(page.locator('#notice')).to_contain_text('No matching')
    page.click('#switch')
    expect(page.locator('#cardB h3')).to_have_text('.ca')
    page.fill('#q','nothing-matches-this-extension-20261224')
    expect(page.locator('#download')).to_be_disabled()
    page.click('#reset')
    page.select_option('#kind','round')
    page.select_option('#status','Retired')
    expect(page.locator('#total')).to_contain_text('134 of')
    with page.expect_download() as result:
        page.click('#download')
    with result.value.path().open() as handle:
        saved=list(csv.reader(handle))
        assert len(saved)==135
        assert all(r[3]=='Retired' and r[6] for r in saved[1:])
    page.click('#more')
    page.click('#back')
    page.click('#reset')
    page.fill('#q','xn--unup4y')
    page.locator('#results button').first.click()
    expect(page.locator('#cardA .spelling')).to_contain_text('xn--unup4y')
    fits()
    page.goto(app+'#left=web&right=merck&month=2021-03&view=wave')
    expect(page.locator('#volume')).to_have_text('0')
    expect(page.locator('#difference')).to_contain_text('Different records')
    expect(page.locator('#historyA')).to_contain_text('Delegation report')
    fits()
    page.close()

def main():
    Path('browser-checks').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory()as work:
        shutil.copytree(ROOT/'dist',Path(work)/'tldtimeline')
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=work))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright()as pl:
                browser=pl.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
                for width in (1280,768,390,320):
                    exercise(browser,f'http://127.0.0.1:{server.server_port}/',width)
                    print('Chromium',width,'passed',flush=True)
                browser.close()
        finally:
            server.shutdown()
            server.server_close()
if __name__=='__main__':main()
