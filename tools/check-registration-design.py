"""Offline design/interaction regression. All HTTP requests intercepted."""
from pathlib import Path
from datetime import datetime, timezone
import shutil,os
from playwright.sync_api import sync_playwright
from registration_test_support import launch_browser, RegistrationHarness, ROOT, ORIGIN, EVENTS
OUT=Path(os.environ.get('DESIGN_SCREENSHOT_DIR','/tmp/unity-design-check'));OUT.mkdir(parents=True,exist_ok=True)
harness=RegistrationHarness();state=harness.state;posts=harness.posts;growth=harness.growth;route=harness.route
with sync_playwright() as p:
 browser=launch_browser(p)
 ctx=browser.new_context(viewport={'width':390,'height':844},reduced_motion='reduce');ctx.route('**/*',route)
 page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.clock.install(time=datetime(2026,12,2,9,0,tzinfo=timezone.utc))
 page.goto(ORIGIN);page.wait_for_timeout(250)
 assert page.locator('#month-filters').count()==1,'month filter controls are missing'
 assert page.locator('#event-list input').count()==6
 assert page.locator('#event-list input').first.get_attribute('value')=='unity-new-year-2027-01-24'
 party_card=page.locator('label:has(#event-unity-new-year-2027-01-24)')
 assert 'event-option-special' in (party_card.get_attribute('class') or '')
 assert party_card.locator('.special-event-badge').inner_text()=='UNITY SPECIAL EVENT'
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
 assert page.locator('#month-filters button[data-month="2027-01"]').count()==1, 'pinned New Year event should remain in January'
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
print('PASS month filters, pinned New Year event, hidden selection retention, removed-event clearing, feed failure and seven widths')
