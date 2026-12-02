"""Offline design/interaction regression. All HTTP requests intercepted; never sends real answers."""
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from datetime import datetime, timezone
import json, mimetypes, shutil, os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('DESIGN_SCREENSHOT_DIR','/tmp/unity-design-check'));OUT.mkdir(parents=True,exist_ok=True)
ORIGIN='https://nyokki519.github.io/Unity_S/'
EVENTS=[
 {'id':'dec-one','title':'初参加歓迎のカフェ交流会','startsAt':'2026-12-06T05:00:00Z','endsAt':None,'location':'品川','category':'カフェ会','url':None},
 {'id':'dec-two','title':'週末のダーツ交流会','startsAt':'2026-12-13T05:00:00Z','endsAt':None,'location':None,'category':'ダーツ会','url':None},
 {'id':'jan-one','title':'新年の読書カフェ会','startsAt':'2027-01-03T02:00:00Z','endsAt':None,'location':'大崎','category':'カフェ会','url':None},
 {'id':'jan-two','title':'ボードゲームを楽しむ休日','startsAt':'2027-01-03T05:00:00Z','endsAt':None,'location':None,'category':'ボードゲーム会','url':None},
 {'id':'feb-one','title':'冬の交流カフェ会','startsAt':'2027-02-07T05:00:00Z','endsAt':None,'location':None,'category':'カフェ会','url':None},
]
state={'events':EVENTS.copy(),'failure':False,'claim':False,'send_failure':False}
posts=[];growth=[]
def route(r):
 u=urlsplit(r.request.url)
 if u.hostname=='nyokki519.github.io' and u.path.startswith('/Unity_S/'):
  rel=u.path.removeprefix('/Unity_S/') or 'index.html';f=ROOT/rel
  if f.is_file():r.fulfill(status=200,body=f.read_bytes(),content_type=mimetypes.guess_type(str(f))[0] or 'application/octet-stream');return
 if u.hostname=='unity-analytics.vercel.app':
  headers={'Access-Control-Allow-Origin':'https://nyokki519.github.io'}
  if u.path=='/api/public/growth':
   if r.request.method=='POST':growth.append(json.loads(r.request.post_data))
   r.fulfill(status=202,headers=headers,json={'ok':True});return
  if state['failure']:r.fulfill(status=503,headers=headers,json={'error':'events_unavailable'});return
  r.fulfill(status=200,headers=headers,json={'version':1,'timeZone':'Asia/Tokyo','months':['2026-12','2027-01','2027-02'],'events':state['events']});return
 if u.hostname=='unity-qr-free-79cc330c2434.kukki519.workers.dev':
  r.fulfill(status=200,headers={'Access-Control-Allow-Origin':'https://nyokki519.github.io'},json={'version':1,'enabled':state['claim'],'entry':'entry.998877'});return
 if u.hostname=='docs.google.com':
  if r.request.method=='POST':posts.append(parse_qs(r.request.post_data or '',keep_blank_values=True))
  if state['send_failure']:r.abort('failed');return
  r.fulfill(status=200,body='mock transport only');return
 r.abort()
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
 ctx=browser.new_context(viewport={'width':390,'height':844},reduced_motion='reduce');ctx.route('**/*',route)
 page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.clock.install(time=datetime(2026,12,2,9,0,tzinfo=timezone.utc))
 page.goto(ORIGIN);page.wait_for_timeout(250)
 assert page.locator('#month-filters').count()==1,'month filter controls are missing'
 assert page.locator('#event-list input').count()==6
 assert page.locator('#event-list input').first.get_attribute('value')=='unity-special-2026-12-19'
 page.locator('#event-dec-one').check()
 january=page.locator('#month-filters button[data-month="2027-01"]');january.click()
 assert january.get_attribute('aria-pressed')=='true'
 assert page.evaluate('document.activeElement.dataset.month')=='2027-01','filter click lost focus'
 assert page.locator('#event-list input').count()==3
 assert page.locator('#event-dec-one').count()==0
 assert '初参加歓迎のカフェ交流会' in page.locator('#selection-status').inner_text()
 assert page.locator('#show-selected-month').is_visible()
 page.locator('#to-details').click()
 assert '12月6日' in page.locator('#selected-event').inner_text(),'month filter silently changed selection'
 page.locator('#edit-event').click();page.locator('#show-selected-month').click()
 assert page.locator('#event-dec-one').is_checked()
 assert page.locator('#month-filters button[data-month="2026-12"]').get_attribute('aria-pressed')=='true'
 page.locator('#month-filters button[data-month="2027-01"]').click();page.locator('#event-jan-one').check()
 page.locator('#to-details').click();assert '1月3日' in page.locator('#selected-event').inner_text()
 page.locator('#edit-event').click();state['events']=[e for e in EVENTS if not e['id'].startswith('jan')]
 page.locator('#refresh-events').click();page.wait_for_timeout(200)
 assert not page.locator('#selected-choice').is_visible(),'removed event still looks selected'
 assert not page.locator('#month-filters button[data-month="2027-01"]').count()
 assert '変更' in page.locator('#feed-status').inner_text()
 state['failure']=True;page.locator('#refresh-events').click();page.wait_for_timeout(200)
 assert page.locator('#event-list input').count()==1
 assert '取得できません' in page.locator('#feed-status').inner_text()
 state.update(events=EVENTS.copy(),failure=False)
 page.goto(ORIGIN);page.wait_for_timeout(200)
 for width in [320,360,390,430,768,1024,1440]:
  page.set_viewport_size({'width':width,'height':900})
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'overflow at {width}'
  page.screenshot(path=str(OUT/f'01-events-{width}.png'),full_page=True)
 assert not errors,errors
 browser.close()
print('PASS month filters, pinned special, hidden selection retention, removed-event clearing, feed failure and seven widths')
