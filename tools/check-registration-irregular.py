"""Combined failures and user actions, with every external write intercepted."""
import os
from playwright.sync_api import sync_playwright
from registration_test_support import RegistrationHarness,launch_browser

def details():
 return {'station':'品川','prices':[{'label':'早割','amount':1800}],'currency':'JPY','basis':'early_bird_base_fee','checkedAt':'2026-12-02T09:00:00Z'}
def enter_details(page):
 page.locator('#event-dec-one').check();page.locator('#to-details').click()
 page.locator('#name').fill('Synthetic irregular participant');page.locator('#experience-first').check()
def delayed_full_status_requires_explicit_reselection(browser):
 h=RegistrationHarness();h.state['catalog_pending']=True
 h.state['catalog_events']=[dict(e) for e in h.state['events']]
 h.state['catalog_events'][0]['registrationDetails']={**details(),'unavailable':True}
 ctx,page,errors=h.new_page(browser);enter_details(page);page.locator('#review-button').click()
 assert page.locator('#review-button').is_disabled() and not h.posts
 h.release_catalogs();page.locator('#event-step').wait_for()
 assert not page.locator('#event-dec-one').is_checked()
 assert page.locator('label:has(#event-dec-one) .fee-unavailable').inner_text()=='満席'
 assert page.locator('#name').input_value()=='Synthetic irregular participant'
 assert not h.posts and not errors;ctx.close()
def catalogue_timeout_keeps_manual_and_published_fallback_usable(browser):
 for manual in [False,True]:
  h=RegistrationHarness();h.state['catalog_pending']=True;ctx,page,errors=h.new_page(browser)
  if manual:
   page.locator('#manual-toggle').check();page.locator('#eventName').fill('Synthetic manual timeout');page.locator('#date').fill('2026-12-10')
   page.locator('#to-details').click();page.locator('#name').fill('Synthetic manual participant');page.locator('#experience-returning').check()
  else:enter_details(page)
  page.clock.fast_forward(23000)
  page.wait_for_function("document.querySelector('#public-events').getAttribute('aria-busy')==='false'")
  assert page.locator('#details').is_visible() and '未確定' in page.locator('#selected-event').inner_text()
  page.locator('#review-button').click();page.locator('#review').wait_for()
  assert not h.posts and not errors
  for route in h.pending_catalogs:route.abort()
  h.pending_catalogs.clear();ctx.close()
def post_timeout_never_retries_even_on_repeated_submit(browser):
 for claim in [False,True]:
  h=RegistrationHarness();h.state.update(claim=claim,send_pending=True)
  ctx,page,errors=h.new_page(browser);enter_details(page);page.locator('#review-button').click();page.locator('#send-button').click()
  page.wait_for_function("document.querySelector('#sending-status').textContent.includes('送信')")
  page.wait_for_timeout(80);assert len(h.posts)==1 and h.pending_sends
  page.clock.fast_forward(16000);page.locator('#result').wait_for()
  assert '確認できません' in page.locator('#result-title').inner_text()
  page.evaluate("document.getElementById('form').dispatchEvent(new Event('submit',{cancelable:true,bubbles:true}))")
  page.clock.fast_forward(60000);assert len(h.posts)==1
  assert not errors
  for route in h.pending_sends:route.abort()
  h.pending_sends.clear();ctx.close()
def clipboard_denial_keeps_line_recovery(browser):
 for claim in [False,True]:
  h=RegistrationHarness();h.state['claim']=claim;ctx,page,errors=h.new_page(browser)
  page.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async()=>{throw Error('synthetic denied')}}})")
  enter_details(page);page.locator('#review-button').click();page.locator('#send-button').click();page.locator('#result').wait_for()
  page.locator('#close-line-send').click();page.locator('#copy-line').click()
  assert 'コピーできません' in page.locator('#copy-status').inner_text()
  assert page.locator('#line-link').is_visible() and page.locator('#line-link').get_attribute('href').startswith(('https://line.me/','https://lin.ee/'))
  assert len(h.posts)==1 and not errors;ctx.close()
def untrusted_metadata_is_text_not_markup(browser):
 h=RegistrationHarness();bad='<img src=x onerror="window.badMetadata=true">'
 h.state['events'][0]['registrationDetails']={**details(),'station':'<svg onload=alert(1)>','prices':[{'label':bad,'amount':1800}]}
 ctx,page,errors=h.new_page(browser)
 card=page.locator('label:has(#event-dec-one)');assert bad in card.inner_text()
 assert not card.locator('img,svg,script').count()
 enter_details(page);page.locator('#review-button').click();page.locator('#send-button').click();page.locator('#result').wait_for()
 assert bad in page.locator('#result-summary').inner_text()
 assert not page.locator('#result-summary img,#result-summary svg,#result-summary script').count()
 assert not page.evaluate('Boolean(window.badMetadata)') and len(h.posts)==1 and not errors;ctx.close()
def departure_during_latest_status_check_cannot_send(browser):
 h=RegistrationHarness();h.state['events'][0]['registrationDetails']=details();ctx,page,errors=h.new_page(browser)
 enter_details(page);page.locator('#review-button').click();page.clock.fast_forward(301000)
 h.state['feed_pending']=True;page.locator('#send-button').click();assert page.locator('#send-button').is_disabled()
 page.evaluate("dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))")
 h.release_feeds();page.wait_for_timeout(100)
 assert not h.posts and page.locator('#name').input_value()=='' and page.locator('#review-summary').inner_text()==''
 assert not errors;ctx.close()
checks=[delayed_full_status_requires_explicit_reselection,catalogue_timeout_keeps_manual_and_published_fallback_usable,post_timeout_never_retries_even_on_repeated_submit,clipboard_denial_keeps_line_recovery,untrusted_metadata_is_text_not_markup,departure_during_latest_status_check_cannot_send]
if os.environ.get('IRREGULAR_CASE'):checks=[c for c in checks if c.__name__==os.environ['IRREGULAR_CASE']]
failures=[]
with sync_playwright() as p:
 browser=launch_browser(p)
 for check in checks:
  try:check(browser);print('PASS',check.__name__,flush=True)
  except Exception as error:failures.append((check.__name__,str(error)));print('FAIL',check.__name__,str(error),flush=True)
 browser.close()
assert not failures,failures
