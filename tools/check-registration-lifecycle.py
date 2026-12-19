"""Offline tests for delayed loading and privacy cleanup across page departure."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
from registration_test_support import RegistrationHarness,launch_browser,ORIGIN
OUT=Path(os.environ.get('LIFECYCLE_SCREENSHOT_DIR','/tmp/unity-lifecycle-check'));OUT.mkdir(parents=True,exist_ok=True)
def review(page,manual=False):
 if manual:
  page.locator('#manual-toggle').check();page.locator('#eventName').fill('Synthetic private gathering');page.locator('#date').fill('2026-12-10')
 else:page.locator('#event-dec-one').check()
 page.locator('#to-details').click();page.locator('#name').fill('Synthetic lifecycle participant');page.locator('#experience-first').check();page.locator('#review-button').click()
def leave(page):page.evaluate("dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))")
def slow_feed_keeps_new_year_event_selectable(browser):
 h=RegistrationHarness();h.state['feed_pending']=True;ctx,page,errors=h.new_page(browser)
 assert h.pending_feeds
 party=page.locator('#event-unity-new-year-2027-01-24')
 assert party.count()==1,'pinned New Year event must remain visible during feed loading'
 assert not party.is_disabled(),'New Year party must not inherit the previous full state'
 assert '新年会🎍' in page.locator('#event-list').inner_text()
 assert '4,000円' in page.locator('#event-list').inner_text()
 assert '読み込' in page.locator('#feed-status').inner_text()
 assert not party.is_checked()
 h.release_feeds();page.wait_for_timeout(100)
 assert not page.locator('#event-unity-new-year-2027-01-24').is_disabled()
 assert not errors,errors;ctx.close()
def failed_refresh_keeps_new_year_event_selectable(browser):
 h=RegistrationHarness();ctx,page,errors=h.new_page(browser)
 h.state['feed_pending']=True;page.locator('#refresh-events').click();page.wait_for_timeout(50)
 party=page.locator('#event-unity-new-year-2027-01-24')
 assert not party.is_disabled(),'New Year party became disabled during refresh'
 h.state['failure']=True;h.release_feeds();page.wait_for_timeout(100)
 assert not page.locator('#event-unity-new-year-2027-01-24').is_disabled(),'feed failure must not mark New Year party full'
 assert '新年会🎍' in page.locator('#event-list').inner_text()
 assert '4,000円' in page.locator('#event-list').inner_text()
 assert not errors,errors;ctx.close()
def failed_feed_preserves_manual_review(browser):
 h=RegistrationHarness();h.state['feed_pending']=True;ctx,page,errors=h.new_page(browser);review(page,manual=True)
 h.state['failure']=True;h.release_feeds();page.wait_for_timeout(100)
 assert page.locator('#review').is_visible(),'unrelated feed failure interrupts free-entry review'
 assert 'Synthetic private gathering' in page.locator('#review-summary').inner_text()
 assert not errors,errors;ctx.close()
def leaving_during_claim_wait_does_not_restart(browser):
 h=RegistrationHarness();h.state.update(claim=True,claim_pending=True);ctx,page,errors=h.new_page(browser);review(page)
 page.locator('#send-button').click();leave(page);h.release_claims();page.wait_for_timeout(150)
 assert not h.posts,'QR completion started a new POST after the page privacy cleanup'
 assert '問い合わせ' in page.locator('#line-link').inner_text(),'late config replaced inquiry-only recovery'
 assert '再申込せず' in page.locator('#result-line-guide').inner_text()
 assert not page.locator('#line-send-dialog').is_visible()
 assert page.locator('#name').input_value()=='' and page.locator('#result-summary').inner_text()==''
 assert '確認できません' in page.locator('#result-title').inner_text()
 assert not errors,errors;ctx.close()
def leaving_during_claim_crypto_does_not_restart(browser):
 h=RegistrationHarness();h.state['claim']=True;ctx,page,errors=h.new_page(browser)
 page.evaluate('''() => {const create=UnityQrClaim.create;UnityQrClaim.create=async crypto=>{const claim=await create(crypto);await new Promise(resolve=>window.releaseSyntheticClaim=resolve);return claim;};}''')
 review(page);page.locator('#send-button').click();page.wait_for_function("typeof releaseSyntheticClaim==='function'")
 leave(page);page.evaluate('releaseSyntheticClaim()');page.wait_for_timeout(100)
 assert not h.posts,'late crypto completion restarted registration after leaving'
 assert page.locator('#result-summary').inner_text()=='' and not page.locator('#line-send-dialog').is_visible()
 assert 'oaMessage' not in page.locator('#line-link').get_attribute('href')
 assert not errors,errors;ctx.close()
def leaving_during_post_keeps_unknown_recovery(browser):
 h=RegistrationHarness();h.state.update(claim=True,send_pending=True);ctx,page,errors=h.new_page(browser);review(page)
 page.locator('#send-button').click();page.wait_for_timeout(100);assert h.pending_sends
 leave(page);h.release_sends();page.wait_for_timeout(150)
 assert len(h.posts)==1
 assert not page.locator('#line-send-dialog').is_visible(),'late transport reopened the contact dialog after leaving'
 assert '確認できません' in page.locator('#result-title').inner_text()
 assert page.locator('#result-summary').inner_text()=='' and page.locator('#name').input_value()==''
 assert not errors,errors;ctx.close()
def completed_departure_clears_private_display(browser):
 h=RegistrationHarness();h.state['claim']=True;ctx,page,errors=h.new_page(browser);review(page,manual=True)
 page.locator('#send-button').click();page.locator('#line-send-dialog').wait_for();leave(page);page.wait_for_timeout(100)
 assert page.locator('#selected-event').inner_text()=='','private free-entry title survives in hidden input summary'
 assert page.locator('#review-summary').inner_text()=='' and page.locator('#result-summary').inner_text()==''
 assert '専用' not in page.locator('#result-line-guide').inner_text(),'dedicated-message guidance survives after the code was cleared'
 assert page.locator('#copy-line').is_hidden()
 assert '問い合わせ' in page.locator('#line-link').inner_text()
 assert len(h.posts)==1 and not errors
 page.screenshot(path=str(OUT/'departed-contact-recovery.png'),full_page=True);ctx.close()
def new_year_deep_link_selects_the_available_event(browser):
 h=RegistrationHarness();h.state['feed_pending']=True;ctx,page,errors=h.new_page(browser,url=ORIGIN+'?event_id=unity-new-year-2027-01-24')
 party=page.locator('#event-unity-new-year-2027-01-24')
 assert party.count()==1,'local New Year event is blocked by the remote feed'
 assert not party.is_disabled() and party.is_checked(),'valid New Year deep link should select the available event'
 h.release_feeds();page.wait_for_timeout(80)
 assert page.locator('#event-unity-new-year-2027-01-24').is_checked()
 assert not page.locator('#event-unity-new-year-2027-01-24').is_disabled()
 assert not errors,errors;ctx.close()
def manual_choice_wins_over_delayed_deep_link(browser):
 h=RegistrationHarness();h.state['feed_pending']=True;ctx,page,errors=h.new_page(browser,url=ORIGIN+'?event_id=jan-one')
 party=page.locator('#event-unity-new-year-2027-01-24')
 assert party.count()==1 and not party.is_disabled(),'New Year event must remain available while the feed loads'
 page.locator('#manual-toggle').check();page.locator('#eventName').fill('Synthetic manual choice');page.locator('#date').fill('2026-12-10')
 h.release_feeds();page.wait_for_timeout(100)
 assert page.locator('#manual-toggle').is_checked(),'late URL selection replaced an explicit manual choice'
 assert not page.locator('#event-jan-one').is_checked()
 assert not page.locator('#event-unity-new-year-2027-01-24').is_disabled()
 assert not errors,errors;ctx.close()
def failed_claim_creation_has_consistent_contact_copy(browser):
 h=RegistrationHarness();h.state['claim']=True;ctx,page,errors=h.new_page(browser)
 page.evaluate("() => {UnityQrClaim.create=async()=>{throw Error('synthetic crypto failure')};}")
 review(page);page.locator('#send-button').click();page.locator('#result').wait_for()
 assert '専用' not in page.locator('#result-summary').inner_text(),'result promises a dedicated message when no claim exists'
 assert '初参加/参加希望' in page.locator('#result-summary').inner_text()
 assert '初参加/参加希望' in page.locator('#line-send-step').inner_text()
 assert len(h.posts)==1 and not errors
 ctx.close()
tests=[slow_feed_keeps_new_year_event_selectable,failed_refresh_keeps_new_year_event_selectable,failed_feed_preserves_manual_review,leaving_during_claim_wait_does_not_restart,leaving_during_claim_crypto_does_not_restart,leaving_during_post_keeps_unknown_recovery,completed_departure_clears_private_display,new_year_deep_link_selects_the_available_event,manual_choice_wins_over_delayed_deep_link,failed_claim_creation_has_consistent_contact_copy]
if os.environ.get('LIFECYCLE_CASE'):tests=[t for t in tests if t.__name__==os.environ['LIFECYCLE_CASE']]
failures=[]
with sync_playwright() as p:
 browser=launch_browser(p)
 for test in tests:
  try:test(browser);print('PASS',test.__name__)
  except AssertionError as e:failures.append((test.__name__,str(e)));print('FAIL',test.__name__,str(e))
 browser.close()
assert not failures,failures
