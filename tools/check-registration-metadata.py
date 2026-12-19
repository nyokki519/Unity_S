"""Synthetic-only integration checks for station and LINE early-bird base fees."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
from registration_test_support import RegistrationHarness,launch_browser
OUT=Path(os.environ.get('METADATA_SCREENSHOT_DIR','/tmp/unity-metadata-check'));OUT.mkdir(parents=True,exist_ok=True)
def detail(amount=1300,checked='2026-12-02T09:00:00Z'):
 return {'station':'品川','prices':[{'label':'早割1','amount':amount}],'currency':'JPY','basis':'early_bird_base_fee','checkedAt':checked}
def enter_review(page):
 page.locator('#event-dec-one').check();page.locator('#to-details').click();page.locator('#name').fill('Synthetic metadata participant');page.locator('#experience-first').check();page.locator('#review-button').click()
def visible_every_step(browser):
 for width in [320,390,1440]:
  h=RegistrationHarness();h.state['events'][0]['registrationDetails']=detail();ctx,page,errors=h.new_page(browser,width=width)
  card=page.locator('label:has(#event-dec-one)');assert 'エリア：品川' in card.inner_text() and '品川駅' not in card.inner_text() and '1,300円' in card.inner_text(),'event card omits station or base fee'
  page.locator('#event-dec-one').check();page.locator('#to-details').click();assert '1,300円' in page.locator('#selected-event').inner_text()
  page.locator('#name').fill('Synthetic metadata participant');page.locator('#experience-first').check();page.locator('#review-button').click();assert 'エリア' in page.locator('#review-summary').inner_text() and '品川' in page.locator('#review-summary').inner_text() and '1,300円' in page.locator('#review-summary').inner_text()
  assert 'LINE割' in page.locator('#review-summary').inner_text() and 'LINE早割' not in page.locator('body').inner_text()
  page.screenshot(path=str(OUT/f'review-{width}.png'),full_page=True)
  page.locator('#send-button').click();page.locator('#result').wait_for();assert '1,300円' in page.locator('#result-summary').inner_text()
  assert len(h.posts)==1 and all('1,300' not in str(value) for value in h.posts[0].values()),'display-only fee leaked into Google payload'
  assert not errors,errors;ctx.close()
def changes_require_reselection(browser):
 h=RegistrationHarness();h.state['events'][0]['registrationDetails']=detail();ctx,page,errors=h.new_page(browser)
 page.locator('#event-dec-one').check();h.state['events'][0]['registrationDetails']=detail(checked='2026-12-02T09:01:00Z');page.locator('#refresh-events').click();page.wait_for_timeout(100);assert page.locator('#event-dec-one').is_checked(),'verification timestamp alone clears selection'
 h.state['events'][0]['registrationDetails']=detail(amount=1500);page.locator('#refresh-events').click();page.wait_for_timeout(100);assert not page.locator('#event-dec-one').is_checked(),'changed fee kept an accepted selection'
 assert 'もう一度' in page.locator('#feed-status').inner_text()
 h.state['events'][0]['registrationDetails']={**detail(amount=1500),'unavailable':True};page.locator('#refresh-events').click();page.wait_for_timeout(100)
 assert page.locator('#event-dec-one').is_disabled(),'newly full event remained selectable after refresh'
 assert '満席' in page.locator('label:has(#event-dec-one)').inner_text()
 assert not errors,errors;ctx.close()
def unavailable_events_are_not_selectable(browser):
 h=RegistrationHarness();h.state['events'][0]['registrationDetails']={**detail(),'unavailable':True}
 ctx,page,errors=h.new_page(browser,url='https://nyokki519.github.io/Unity_S/?event_id=dec-one')
 full=page.locator('#event-dec-one')
 assert full.is_disabled(),'event marked unavailable by the feed must be disabled'
 assert not full.is_checked(),'deep link must not select an unavailable event'
 assert '満席' in page.locator('label:has(#event-dec-one)').inner_text()
 page.locator('#to-details').click()
 assert page.locator('#details').is_hidden() and page.locator('#error-event').inner_text(),'an unavailable event must not advance to details'
 assert not errors,errors;ctx.close()
def legacy_fallback_and_unknown(browser):
 for failure in ['http','invalid']:
  h=RegistrationHarness();h.state['catalog_failure']=failure;ctx,page,errors=h.new_page(browser)
  assert '/api/public/registration-events' in h.feed_paths,'catalog failure did not fall back to legacy'
  card=page.locator('label:has(#event-dec-one)');assert '未確定' in card.inner_text()
  party=page.locator('label:has(#event-unity-new-year-2027-01-24)')
  assert party.count() == 1, 'pinned New Year event card missing during legacy fallback'
  party_text = party.inner_text()
  assert '新年会🎍' in party_text, 'pinned New Year title missing during legacy fallback: ' + repr(party_text)
  assert '別途ご案内' in party_text, 'separate fee notice missing during legacy fallback: ' + repr(party_text)
  assert not party.locator('input').is_disabled(), 'pinned New Year event disabled during legacy fallback: ' + repr(party_text)
  enter_review(page);assert 'LINE割' in page.locator('#review-summary').inner_text() and '未確定' in page.locator('#review-summary').inner_text()
  assert not errors,errors;ctx.close()
def multi_age_and_manual(browser):
 h=RegistrationHarness();d=detail();d['prices']=[{'label':'20代 早割チケット','amount':3500},{'label':'30代 早割チケット','amount':4200}];h.state['events'][0]['registrationDetails']=d
 ctx,page,errors=h.new_page(browser,width=320);card=page.locator('label:has(#event-dec-one)');assert '20代 3,500円' in card.inner_text() and '30代 4,200円' in card.inner_text()
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');card.scroll_into_view_if_needed();page.screenshot(path=str(OUT/'age-prices-320.png'))
 page.locator('#manual-toggle').check();page.locator('#eventName').fill('Synthetic manual event');page.locator('#date').fill('2026-12-10');page.locator('#to-details').click();assert '未確定' in page.locator('#selected-event').inner_text()
 assert not errors,errors;ctx.close()
def stale_review_cannot_send_old_terms(browser):
 for outcome in ['price','removed']:
  h=RegistrationHarness();h.state['events'][0]['registrationDetails']=detail();ctx,page,errors=h.new_page(browser);enter_review(page)
  if outcome=='price':h.state['events'][0]['registrationDetails']=detail(amount=1500,checked='2026-12-02T09:05:01Z')
  else:h.state['events']=[]
  page.clock.fast_forward(301000);page.locator('#send-button').click();page.wait_for_timeout(200)
  assert not h.posts,'stale confirmation posted an event without verifying current terms'
  assert page.locator('#event-step').is_visible(),'changed/removed event was not returned to selection'
  assert page.locator('#name').input_value()=='Synthetic metadata participant'
  assert not errors,errors;ctx.close()
def stale_details_shows_visible_refresh_feedback(browser):
 h=RegistrationHarness();h.state['events'][0]['registrationDetails']=detail();ctx,page,errors=h.new_page(browser)
 page.locator('#event-dec-one').check();page.locator('#to-details').click();page.locator('#name').fill('Synthetic refresh participant');page.locator('#experience-first').check()
 page.clock.fast_forward(301000);h.state['feed_pending']=True;page.locator('#review-button').click();page.wait_for_timeout(50)
 button=page.locator('#review-button');assert button.is_disabled() and '確認しています' in button.inner_text(),'latest-info check gives no visible waiting feedback'
 h.state['events'][0]['registrationDetails']=detail(checked='2026-12-02T09:05:01Z');h.release_feeds();page.locator('#review').wait_for()
 assert not button.is_disabled() and button.get_attribute('aria-busy')=='false'
 assert not errors,errors;ctx.close()
def manual_date_fits_mobile_and_venue_notice_is_below_area(browser):
 for width in [280,320,360,390,430]:
  h=RegistrationHarness();h.state['events'][0]['registrationDetails']=detail();ctx,page,errors=h.new_page(browser,width=width,context_options={'is_mobile':True,'has_touch':True,'locale':'ja-JP'})
  card=page.locator('label:has(#event-dec-one)');notice=card.locator('.venue-note')
  assert notice.count()==1 and notice.inner_text()=='会場の詳細は別途ご案内します','venue notice is missing'
  assert notice.bounding_box()['y']>=card.locator('.registration-terms').bounding_box()['y']+card.locator('.registration-terms').bounding_box()['height']-1,'venue notice is not on a separate line'
  assert 'エリア：未確定' not in page.locator('body').inner_text()
  page.locator('#manual-toggle').check();page.locator('#eventName').fill('Synthetic manual mobile event');page.locator('#date').fill('2026-12-19')
  date=page.locator('#date');date.scroll_into_view_if_needed();bounds=date.bounding_box();field=page.locator('#manual-fields .field').last.bounding_box()
  assert bounds['x']>=field['x']-1 and bounds['x']+bounds['width']<=field['x']+field['width']+1,('date field escapes its container',width,bounds,field)
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),('manual form overflows',width)
  page.screenshot(path=str(OUT/f'manual-date-{width}.png'),full_page=False)
  page.locator('#to-details').click();assert '別途ご案内' in page.locator('#selected-event').inner_text()
  assert not errors,errors;ctx.close()
failures=[]
with sync_playwright() as p:
 browser=launch_browser(p)
 for test in [visible_every_step,changes_require_reselection,unavailable_events_are_not_selectable,legacy_fallback_and_unknown,multi_age_and_manual,stale_review_cannot_send_old_terms,stale_details_shows_visible_refresh_feedback,manual_date_fits_mobile_and_venue_notice_is_below_area]:
  try:test(browser);print('PASS',test.__name__)
  except AssertionError as e:failures.append((test.__name__,str(e)));print('FAIL',test.__name__,str(e))
 browser.close()
assert not failures,failures
