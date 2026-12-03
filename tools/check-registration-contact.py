"""Focused offline checks for validation, async QR and immutable submission UI."""
import shutil,os
from pathlib import Path
from playwright.sync_api import sync_playwright
from registration_test_support import launch_browser, RegistrationHarness,ORIGIN
OUT=Path(os.environ.get('CONTACT_SCREENSHOT_DIR','/tmp/unity-contact-check'));OUT.mkdir(parents=True,exist_ok=True)
def enter_review(page,name='Synthetic participant'):
 page.locator('#event-dec-one').check();page.locator('#to-details').click()
 page.locator('#name').fill(name);page.locator('#experience-first').check();page.locator('#review-button').click()
def validation_focus(browser):
 h=RegistrationHarness();ctx,page,errors=h.new_page(browser)
 page.locator('#to-details').click()
 assert page.evaluate('document.activeElement.id').startswith('event-'),'unselected event focuses an unrelated control'
 assert page.locator('#public-events').get_attribute('aria-invalid')=='true'
 page.locator('#event-dec-one').check();page.locator('#to-details').click();page.locator('#review-button').click()
 assert page.evaluate('document.activeElement.id')=='name'
 page.locator('#name').fill('Synthetic participant');page.locator('#review-button').click()
 assert page.evaluate('document.activeElement.id')=='experience-first'
 assert page.locator('.experience-field').get_attribute('aria-invalid')=='true'
 page.locator('#experience-first').check();assert page.locator('.experience-field').get_attribute('aria-invalid')=='false'
 assert not errors,errors;ctx.close()
def delayed_qr_copy(browser):
 h=RegistrationHarness();h.state.update(claim=True,claim_pending=True)
 ctx,page,errors=h.new_page(browser);enter_review(page)
 assert h.pending_claims,'QR request did not start'
 h.release_claims();page.wait_for_timeout(100)
 assert '専用' in page.locator('#review-line-guide').inner_text(),'resolved QR config did not update the visible guide'
 assert '専用' in page.locator('#review-summary').inner_text(),'review summary still tells people to send the legacy message'
 assert '初参加/参加希望' not in page.locator('#review-summary').inner_text()
 page.screenshot(path=str(OUT/'02-qr-aware-review.png'),full_page=True)
 assert not errors,errors;ctx.close()
def immutable_send(browser):
 h=RegistrationHarness();h.state.update(claim=True,claim_pending=True,send_pending=True)
 ctx,page,errors=h.new_page(browser);enter_review(page,'Synthetic original')
 page.locator('#send-button').click()
 assert page.locator('#edit-details').is_disabled(),'edit action remains active during pending QR config'
 assert page.locator('#edit-event').is_disabled() and page.locator('#name').is_disabled()
 assert '送信' in page.locator('#sending-status').inner_text()
 # Even a script changing the DOM cannot change the already accepted submission snapshot.
 page.evaluate("document.getElementById('name').value='Synthetic altered';document.getElementById('experience-returning').checked=true")
 h.release_claims();page.wait_for_timeout(100)
 assert h.pending_sends,'submission did not reach mock transport'
 h.release_sends();page.locator('#result').wait_for()
 assert len(h.posts)==1
 assert h.posts[0]['entry.1786168698']==['Synthetic original']
 assert h.posts[0]['entry.232206764']==['初めて']
 assert 'Synthetic original' in page.locator('#result-summary').inner_text()
 assert 'Synthetic altered' not in page.locator('#result-summary').inner_text()
 assert '初めて' in page.locator('#result-summary').inner_text()
 assert page.locator('#line-send-dialog').is_visible()
 page.screenshot(path=str(OUT/'03-send-line-dialog.png'),full_page=False)
 assert not errors,errors;ctx.close()
def pending_refresh_blocks_confirmation(browser):
 for outcome in ['removed','failure','unchanged']:
  h=RegistrationHarness();h.state['send_pending']=True
  ctx,page,errors=h.new_page(browser)
  h.state['feed_pending']=True;page.locator('#refresh-events').click();page.wait_for_timeout(50)
  enter_review(page);page.wait_for_timeout(80)
  assert page.locator('#details').is_visible(),'confirmation used a listing that is still refreshing'
  assert h.pending_feeds
  assert not h.posts,'published submission did not wait for the active refresh'
  if outcome=='removed':h.state['events']=[]
  if outcome=='failure':h.state['failure']=True
  h.release_feeds();page.wait_for_timeout(100)
  if outcome=='unchanged':
   page.locator('#review').wait_for();page.locator('#send-button').click();page.wait_for_timeout(80)
   assert h.pending_sends and len(h.posts)==1
   h.release_sends();page.locator('#result').wait_for()
  else:
   assert page.locator('#event-step').is_visible(),'invalidated event was not returned to selection'
   assert not h.posts,'invalidated event was submitted after refresh'
   assert page.locator('#name').input_value()=='Synthetic participant'
  assert not errors,errors;ctx.close()
failures=[]
with sync_playwright() as p:
 browser=launch_browser(p)
 for test in [validation_focus,delayed_qr_copy,immutable_send,pending_refresh_blocks_confirmation]:
  try:test(browser);print('PASS',test.__name__)
  except AssertionError as e:failures.append((test.__name__,str(e)));print('FAIL',test.__name__,str(e))
 browser.close()
assert not failures,failures
