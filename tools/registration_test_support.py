"""Synthetic-only HTTP boundary for repeatable registration browser checks."""
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from datetime import datetime, timezone
import json, mimetypes, os, shutil
ROOT=Path(__file__).resolve().parents[1]
ORIGIN='https://nyokki519.github.io/Unity_S/'
EVENTS=[
 {'id':'dec-one','title':'初参加歓迎のカフェ交流会','startsAt':'2026-12-06T05:00:00Z','endsAt':None,'location':'品川','category':'カフェ会','url':None},
 {'id':'dec-two','title':'週末のダーツ交流会','startsAt':'2026-12-13T05:00:00Z','endsAt':None,'location':None,'category':'ダーツ会','url':None},
 {'id':'jan-one','title':'新年の読書カフェ会','startsAt':'2027-01-03T02:00:00Z','endsAt':None,'location':'大崎','category':'カフェ会','url':None},
 {'id':'jan-two','title':'ボードゲームを楽しむ休日','startsAt':'2027-01-03T05:00:00Z','endsAt':None,'location':None,'category':'ボードゲーム会','url':None},
 {'id':'feb-one','title':'冬の交流カフェ会','startsAt':'2027-02-07T05:00:00Z','endsAt':None,'location':None,'category':'カフェ会','url':None},
]
def launch_browser(playwright):
 mode=os.environ.get('REGISTRATION_BROWSER','chromium')
 if mode=='webkit':
  options={'executable_path':os.environ['WEBKIT_EXECUTABLE']} if os.environ.get('WEBKIT_EXECUTABLE') else {}
  return playwright.webkit.launch(headless=True,**options)
 if mode=='chromium':
  return playwright.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox'])
 raise ValueError('Unsupported registration browser')

class RegistrationHarness:
 def __init__(self):
  self.state={'events':[dict(e) for e in EVENTS],'failure':False,'claim':False,'claim_pending':False,'feed_pending':False,'send_pending':False,'send_failure':False,'catalog_failure':None,'catalog_pending':False,'legacy_pending':False,'catalog_events':None,'legacy_failure':None}
  self.posts=[];self.growth=[];self.feed_paths=[];self.pending_claims=[];self.pending_feeds=[];self.pending_catalogs=[];self.pending_legacy=[];self.pending_sends=[]
  self.headers={'Access-Control-Allow-Origin':'https://nyokki519.github.io','Access-Control-Allow-Headers':'Content-Type','Access-Control-Allow-Methods':'POST,GET,OPTIONS'}
 def claim_response(self,r):
  r.fulfill(status=200,headers=self.headers,json={'version':1,'enabled':self.state['claim'],'entry':'entry.998877'})
 def feed_response(self,r):
  catalog=urlsplit(r.request.url).path=='/api/public/registration-catalog'
  failure=self.state['catalog_failure'] if catalog else self.state['legacy_failure']
  if failure:
   r.fulfill(status=503 if failure=='http' else 200,headers=self.headers,json={'error':'feed_unavailable'});return
  if self.state['failure']:r.fulfill(status=503,headers=self.headers,json={'error':'events_unavailable'});return
  events=self.state['catalog_events'] if catalog and self.state['catalog_events'] is not None else self.state['events']
  r.fulfill(status=200,headers=self.headers,json={'version':1,'timeZone':'Asia/Tokyo','months':['2026-12','2027-01','2027-02'],'events':events})
 def release_catalogs(self):
  for r in self.pending_catalogs:self.feed_response(r)
  self.pending_catalogs.clear();self.state['catalog_pending']=False
 def release_legacy(self):
  for r in self.pending_legacy:self.feed_response(r)
  self.pending_legacy.clear();self.state['legacy_pending']=False
 def release_claims(self):
  for r in self.pending_claims:self.claim_response(r)
  self.pending_claims.clear();self.state['claim_pending']=False
 def release_feeds(self):
  for r in self.pending_feeds:self.feed_response(r)
  self.pending_feeds.clear();self.state['feed_pending']=False
 def release_sends(self):
  for r in self.pending_sends:r.fulfill(status=200,body='mock transport only')
  self.pending_sends.clear();self.state['send_pending']=False
 def route(self,r):
  u=urlsplit(r.request.url)
  if u.hostname=='nyokki519.github.io' and u.path.startswith('/Unity_S/'):
   rel=u.path.removeprefix('/Unity_S/') or 'index.html';f=ROOT/rel
   if f.is_file():r.fulfill(status=200,body=f.read_bytes(),content_type=mimetypes.guess_type(str(f))[0] or 'application/octet-stream');return
  if u.hostname=='unity-analytics.vercel.app':
   if u.path=='/api/public/growth':
    if r.request.method=='POST':self.growth.append(json.loads(r.request.post_data))
    r.fulfill(status=202,headers=self.headers,json={'ok':True});return
   self.feed_paths.append(u.path)
   if self.state['feed_pending']:self.pending_feeds.append(r);return
   if u.path=='/api/public/registration-catalog' and self.state['catalog_pending']:self.pending_catalogs.append(r);return
   if u.path!='/api/public/registration-catalog' and self.state['legacy_pending']:self.pending_legacy.append(r);return
   self.feed_response(r);return
  if u.hostname=='unity-qr-free-79cc330c2434.kukki519.workers.dev':
   if self.state['claim_pending']:self.pending_claims.append(r);return
   self.claim_response(r);return
  if u.hostname=='docs.google.com':
   if r.request.method=='POST':self.posts.append(parse_qs(r.request.post_data or '',keep_blank_values=True))
   if self.state['send_failure']:r.abort('failed');return
   if self.state['send_pending']:self.pending_sends.append(r);return
   r.fulfill(status=200,body='mock transport only');return
  r.abort()
 def new_page(self,browser,width=390,height=844,url=ORIGIN,context_options=None):
  context=browser.new_context(viewport={'width':width,'height':height},reduced_motion='reduce',**(context_options or {}));context.route('**/*',self.route)
  page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.clock.install(time=datetime(2026,12,2,9,0,tzinfo=timezone.utc))
  page.goto(url);page.wait_for_timeout(100)
  return context,page,errors
