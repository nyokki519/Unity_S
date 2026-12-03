"""Offline races: speed must never bypass event/fee checks or lose user input."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
from registration_test_support import RegistrationHarness,launch_browser,EVENTS,ORIGIN
OUT=Path(os.environ.get('SPEED_SCREENSHOT_DIR','/tmp/unity-speed-check'));OUT.mkdir(parents=True,exist_ok=True)
def enriched(events=None):
 return [{**e,'endsAt':e.get('endsAt') or e['startsAt'],'registrationDetails':{'station':'品川','prices':[{'label':'早割1','amount':1300}],'currency':'JPY','basis':'early_bird_base_fee','checkedAt':'2026-12-02T09:00:00Z'}} for e in (events or EVENTS)]
def preview_page(browser,url=ORIGIN):
 h=RegistrationHarness();h.state.update(catalog_pending=True,catalog_events=enriched());ctx,page,errors=h.new_page(browser,url=url)
 page.locator('#event-dec-one').wait_for(timeout=5000)
 assert '/api/public/registration-catalog' in h.feed_paths and '/api/public/registration-events' in h.feed_paths,'basic and verified requests were not started in parallel'
 assert page.locator('#event-dec-one').count()==1,'basic event list waits for slow catalog'
 return h,ctx,page,errors
def choose_and_type(page):
 page.locator('#event-dec-one').check();page.locator('#to-details').click();page.locator('#name').fill('Synthetic fast participant');page.locator('#experience-first').check()
def preview_is_usable_and_enrichment_keeps_input(browser):
 h,ctx,page,errors=preview_page(browser);assert '確認中' in page.locator('label:has(#event-dec-one)').inner_text()
 choose_and_type(page);assert '確認中' in page.locator('#selected-event').inner_text()
 h.release_catalogs();page.wait_for_function("document.querySelector('#selected-event').textContent.includes('1,300円')")
 assert page.locator('#details').is_visible() and page.locator('#name').input_value()=='Synthetic fast participant'
 assert page.locator('#event-dec-one').is_checked() and page.locator('#experience-first').is_checked()
 page.locator('#review-button').click();page.locator('#review').wait_for();assert '1,300円' in page.locator('#review-summary').inner_text()
 page.screenshot(path=str(OUT/'enriched-review.png'),full_page=True);assert not h.posts and not errors;ctx.close()
def review_waits_for_verification(browser):
 h,ctx,page,errors=preview_page(browser);choose_and_type(page);page.locator('#review-button').click()
 assert page.locator('#details').is_visible() and page.locator('#review-button').is_disabled() and not h.posts
 h.release_catalogs();page.locator('#review').wait_for();assert '1,300円' in page.locator('#review-summary').inner_text()
 assert not h.posts and not errors;ctx.close()
def changed_or_removed_events_require_reselection(browser):
 for outcome in ['changed','removed']:
  h,ctx,page,errors=preview_page(browser);choose_and_type(page)
  if outcome=='changed':h.state['catalog_events'][0]['title']='Changed public event'
  else:h.state['catalog_events']=h.state['catalog_events'][1:]
  h.release_catalogs();page.locator('#event-step').wait_for();assert page.locator('#name').input_value()=='Synthetic fast participant'
  assert not page.locator('input[name="event-choice"]:checked').count() and not h.posts
  assert not errors,errors;ctx.close()
def fast_catalog_wins_over_late_basic(browser):
 h=RegistrationHarness();h.state.update(legacy_pending=True,catalog_events=enriched());ctx,page,errors=h.new_page(browser)
 page.wait_for_function("document.querySelector('#event-dec-one')?.closest('label').textContent.includes('1,300円')")
 page.locator('#event-dec-one').check();h.release_legacy();page.wait_for_timeout(100)
 assert '1,300円' in page.locator('label:has(#event-dec-one)').inner_text() and page.locator('#event-dec-one').is_checked()
 assert not errors,errors;ctx.close()
def failed_verification_preserves_basic_input_with_unknown_price(browser):
 for failure in ['http','invalid']:
  h,ctx,page,errors=preview_page(browser);choose_and_type(page);h.state['catalog_failure']=failure;h.release_catalogs()
  page.wait_for_function("document.querySelector('#public-events').getAttribute('aria-busy')==='false'")
  assert page.locator('#details').is_visible() and page.locator('#name').input_value()=='Synthetic fast participant'
  assert '未確定' in page.locator('#selected-event').inner_text() and '確認中' not in page.locator('#selected-event').inner_text()
  page.locator('#review-button').click();page.locator('#review').wait_for();assert '未確定' in page.locator('#review-summary').inner_text()
  assert not errors,errors;ctx.close()
def focus_filter_and_hidden_selection_survive_enrichment(browser):
 h,ctx,page,errors=preview_page(browser);page.locator('#event-dec-one').check();button=page.locator('#month-filters button[data-month="2027-01"]');button.click()
 h.release_catalogs();page.wait_for_function("document.querySelector('#public-events').getAttribute('aria-busy')==='false'")
 assert page.evaluate('document.activeElement.dataset.month')=='2027-01'
 assert button.get_attribute('aria-pressed')=='true' and page.locator('#selected-choice').is_visible()
 page.locator('#show-selected-month').click();assert page.locator('#event-dec-one').is_checked()
 assert not errors,errors;ctx.close()
def new_deep_link_waits_without_false_error(browser):
 h=RegistrationHarness();h.state.update(catalog_pending=True,catalog_events=enriched()+[{**enriched()[0],'id':'future-new','title':'Synthetic new event'}]);ctx,page,errors=h.new_page(browser,url=ORIGIN+'?event_id=future-new')
 assert '指定されたイベントは選択できません' not in page.locator('#feed-status').inner_text()
 h.release_catalogs();page.locator('#event-future-new').wait_for();assert page.locator('#event-future-new').is_checked()
 assert not errors,errors;ctx.close()
def manual_send_ignores_late_catalog(browser):
 h,ctx,page,errors=preview_page(browser);page.locator('#manual-toggle').check();page.locator('#eventName').fill('Synthetic manual speed');page.locator('#date').fill('2026-12-10');page.locator('#to-details').click();page.locator('#name').fill('Synthetic manual participant');page.locator('#experience-returning').check();page.locator('#review-button').click();page.locator('#send-button').click();page.locator('#result').wait_for()
 h.release_catalogs();page.wait_for_timeout(100);assert page.locator('#result').is_visible() and 'Synthetic manual participant' in page.locator('#result-summary').inner_text();assert len(h.posts)==1 and not errors;ctx.close()
def departure_does_not_repopulate_cleared_summary(browser):
 h,ctx,page,errors=preview_page(browser);choose_and_type(page);page.evaluate("dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))");h.release_catalogs();page.wait_for_timeout(100)
 assert page.locator('#selected-event').inner_text()=='' and page.locator('#name').input_value()=='' and not h.posts
 assert not errors,errors;ctx.close()
def known_preview_terms_cannot_be_replaced_as_enrichment(browser):
 h=RegistrationHarness();h.state.update(catalog_pending=True,events=enriched(),catalog_events=enriched());h.state['catalog_events'][0]['registrationDetails']['prices'][0]['amount']=1500
 ctx,page,errors=h.new_page(browser);page.locator('#event-dec-one').check();h.release_catalogs()
 page.wait_for_function("document.querySelector('#public-events').getAttribute('aria-busy')==='false'")
 assert not page.locator('#event-dec-one').is_checked(),'known price change was treated as harmless enrichment'
 assert not errors,errors;ctx.close()
def basic_failure_still_uses_catalog_and_both_failures_stay_safe(browser):
 for catalog_fails in [False,True]:
  h=RegistrationHarness();h.state.update(legacy_failure='http',catalog_pending=True,catalog_events=enriched());ctx,page,errors=h.new_page(browser)
  if catalog_fails:h.state['catalog_failure']='http'
  h.release_catalogs();page.wait_for_function("document.querySelector('#public-events').getAttribute('aria-busy')==='false'")
  if catalog_fails:
   assert page.locator('#feed-status').get_attribute('data-state')=='error' and page.locator('#manual-toggle').is_enabled()
  else:assert '1,300円' in page.locator('label:has(#event-dec-one)').inner_text()
  assert not h.posts and not errors;ctx.close()
def explicit_choice_wins_over_delayed_url_and_radio_focus_stays(browser):
 h,ctx,page,errors=preview_page(browser,ORIGIN+'?event_id=jan-one');page.locator('#event-dec-one').check();page.locator('#event-dec-one').focus();h.release_catalogs()
 page.wait_for_function("document.querySelector('#public-events').getAttribute('aria-busy')==='false'")
 assert page.locator('#event-dec-one').is_checked() and not page.locator('#event-jan-one').is_checked()
 assert page.evaluate('document.activeElement.id')=='event-dec-one'
 assert not errors,errors;ctx.close()
def fallback_freshness_uses_basic_receipt_time(browser):
 h,ctx,page,errors=preview_page(browser);choose_and_type(page)
 page.clock.fast_forward(20000);h.state['catalog_failure']='http';h.release_catalogs()
 page.wait_for_function("document.querySelector('#public-events').getAttribute('aria-busy')==='false'")
 page.clock.fast_forward(281000);h.state.update(catalog_failure=None,catalog_pending=True)
 for e in h.state['catalog_events']:e['registrationDetails']['checkedAt']='2026-12-02T09:05:01Z'
 page.locator('#review-button').click();page.wait_for_timeout(50)
 assert page.locator('#details').is_visible() and page.locator('#review-button').is_disabled() and h.pending_catalogs,'failed verification incorrectly extended basic-list freshness'
 h.release_catalogs();page.wait_for_function("document.querySelector('#public-events').getAttribute('aria-busy')==='false'")
 assert not errors,errors;ctx.close()
tests=[preview_is_usable_and_enrichment_keeps_input,review_waits_for_verification,changed_or_removed_events_require_reselection,fast_catalog_wins_over_late_basic,failed_verification_preserves_basic_input_with_unknown_price,focus_filter_and_hidden_selection_survive_enrichment,new_deep_link_waits_without_false_error,manual_send_ignores_late_catalog,departure_does_not_repopulate_cleared_summary,known_preview_terms_cannot_be_replaced_as_enrichment,basic_failure_still_uses_catalog_and_both_failures_stay_safe,explicit_choice_wins_over_delayed_url_and_radio_focus_stays,fallback_freshness_uses_basic_receipt_time]
if os.environ.get('SPEED_CASE'):tests=[t for t in tests if t.__name__==os.environ['SPEED_CASE']]
failures=[]
with sync_playwright() as p:
 browser=launch_browser(p)
 for test in tests:
  try:test(browser);print('PASS',test.__name__)
  except AssertionError as e:failures.append((test.__name__,str(e)));print('FAIL',test.__name__,str(e))
 browser.close()
assert not failures,failures
