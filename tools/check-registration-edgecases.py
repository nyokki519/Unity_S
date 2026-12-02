"""Offline long-lived page and date-boundary regressions."""
import shutil
from datetime import datetime,timezone
from playwright.sync_api import sync_playwright
from registration_test_support import RegistrationHarness

def enter_details(page):
 page.locator('#event-dec-one').check();page.locator('#to-details').click()
 page.locator('#name').fill('Synthetic retained participant');page.locator('#experience-first').check()
def auto_refresh_keeps_filter_focus(browser):
 h=RegistrationHarness();ctx,page,errors=h.new_page(browser)
 page.locator('#month-filters button[data-month="2027-01"]').click()
 page.clock.fast_forward(300001);page.wait_for_timeout(100)
 assert page.evaluate('document.activeElement.dataset.month')=='2027-01','automatic refresh destroyed the focused filter button'
 assert page.locator('#month-filters button[data-month="2027-01"]').get_attribute('aria-pressed')=='true'
 assert not errors,errors;ctx.close()
def event_expires_in_details(browser):
 h=RegistrationHarness();ctx,page,errors=h.new_page(browser);enter_details(page)
 page.clock.set_fixed_time(datetime(2026,12,6,5,0,1,tzinfo=timezone.utc));page.locator('#review-button').click()
 assert page.locator('#event-step').is_visible(),'expired event left its error in a hidden event panel'
 assert page.locator('#event-dec-one').count()==0,'expired card remains selectable'
 assert '開始' in page.locator('#error-event').inner_text()
 assert page.evaluate('document.activeElement.id').startswith('event-')
 assert page.locator('#name').input_value()=='Synthetic retained participant'
 assert not h.posts and not errors;ctx.close()
def event_expires_in_review(browser):
 h=RegistrationHarness();ctx,page,errors=h.new_page(browser);enter_details(page);page.locator('#review-button').click()
 page.clock.set_fixed_time(datetime(2026,12,6,5,0,1,tzinfo=timezone.utc));page.locator('#send-button').click()
 assert not h.posts
 assert page.locator('#event-step').is_visible(),'expired event returned to participant input instead of event selection'
 assert page.locator('#event-dec-one').count()==0
 page.locator('#event-jan-one').check();page.locator('#to-details').click()
 assert page.locator('#name').input_value()=='Synthetic retained participant'
 assert not errors,errors;ctx.close()
def manual_date_expires_in_review(browser):
 h=RegistrationHarness();ctx,page,errors=h.new_page(browser)
 page.locator('#manual-toggle').check();page.locator('#eventName').fill('Synthetic private gathering');page.locator('#date').fill('2026-12-03');page.locator('#to-details').click()
 page.locator('#name').fill('Synthetic participant');page.locator('#experience-returning').check();page.locator('#review-button').click()
 page.clock.set_fixed_time(datetime(2026,12,4,0,0,tzinfo=timezone.utc));page.locator('#send-button').click()
 assert not h.posts
 assert page.locator('#event-step').is_visible(),'invalid manual date returned to the wrong panel'
 assert page.evaluate('document.activeElement.id')=='date'
 assert page.locator('#eventName').input_value()=='Synthetic private gathering'
 assert not errors,errors;ctx.close()
failures=[]
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
 for test in [auto_refresh_keeps_filter_focus,event_expires_in_details,event_expires_in_review,manual_date_expires_in_review]:
  try:test(browser);print('PASS',test.__name__)
  except AssertionError as e:failures.append((test.__name__,str(e)));print('FAIL',test.__name__,str(e))
 browser.close()
assert not failures,failures
