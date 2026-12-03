"""Compare first-list latency against a git revision using identical public-data replay.
All network requests are intercepted; no answers, messages or payments are sent.
"""
import argparse,asyncio,json,mimetypes,shutil,subprocess,time
from pathlib import Path
from datetime import datetime,timezone
from urllib.parse import urlsplit
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1];ORIGIN='https://nyokki519.github.io/Unity_S/'
parser=argparse.ArgumentParser();parser.add_argument('--fixtures',type=Path,required=True);parser.add_argument('--baseline',required=True);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--catalog-delay',type=float,default=4);args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
basic=json.loads((args.fixtures/'registration-events.json').read_text());catalog=json.loads((args.fixtures/'registration-catalog.json').read_text())
for e in catalog['events']:
 if e.get('registrationDetails'):e['registrationDetails']['checkedAt']='2026-12-03T09:00:00Z'
old=subprocess.check_output(['git','show',args.baseline+':registration.js'],cwd=ROOT);new=(ROOT/'registration.js').read_bytes()
async def run(browser,source,label):
 ctx=await browser.new_context(viewport={'width':390,'height':844});page=await ctx.new_page();await page.clock.install(time=datetime(2026,12,3,9,0,tzinfo=timezone.utc));errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 async def route(r):
  u=urlsplit(r.request.url)
  if u.hostname=='nyokki519.github.io' and u.path.startswith('/Unity_S/'):
   rel=u.path.removeprefix('/Unity_S/') or 'index.html';file=ROOT/rel
   if file.is_file():await r.fulfill(status=200,body=source if rel=='registration.js' else file.read_bytes(),content_type=mimetypes.guess_type(str(file))[0] or 'application/octet-stream');return
  headers={'Access-Control-Allow-Origin':'https://nyokki519.github.io'}
  if u.hostname=='unity-analytics.vercel.app':
   if u.path=='/api/public/growth':await r.fulfill(status=202,headers=headers,json={'ok':True});return
   full=u.path=='/api/public/registration-catalog';await asyncio.sleep(args.catalog_delay if full else .15);await r.fulfill(status=200,headers=headers,json=catalog if full else basic);return
  if 'workers.dev' in u.hostname:await r.fulfill(status=200,headers=headers,json={'version':1,'enabled':False});return
  await r.abort()
 await ctx.route('**/*',route)
 start=time.monotonic();await page.goto(ORIGIN,wait_until='domcontentloaded');await page.locator('#event-list input').nth(1).wait_for();first=(time.monotonic()-start)*1000
 phase=await page.locator('#feed-status').get_attribute('data-state')
 await page.screenshot(path=str(args.output/(label+'-first-list.png')))
 await page.wait_for_function("document.querySelector('#public-events').getAttribute('aria-busy')==='false'");settled=(time.monotonic()-start)*1000
 result={'firstListMs':round(first),'detailsSettledMs':round(settled),'phaseAtFirstList':phase,'choices':await page.locator('#event-list input').count(),'errors':errors};assert not errors,errors
 await ctx.close();return result
async def main():
 async with async_playwright() as p:
  browser=await p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
  result={'catalogDelaySeconds':args.catalog_delay,'basicDelaySeconds':.15,'before':await run(browser,old,'before'),'after':await run(browser,new,'after')};await browser.close()
  (args.output/'controlled-speed.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
asyncio.run(main())
