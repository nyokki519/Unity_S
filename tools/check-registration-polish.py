"""Synthetic design regression: source identity, fee legibility and LINE next action."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
from registration_test_support import RegistrationHarness,launch_browser
OUT=Path(os.environ.get('POLISH_SCREENSHOT_DIR','/tmp/unity-polish-check'));OUT.mkdir(parents=True,exist_ok=True)
TITLE='【20代限定】【初参加・初心者🔰歓迎】出会いと成長のあるカフェ会'
def harness(prices=None):
 h=RegistrationHarness();e=h.state['events'][0];e['title']=TITLE
 e['registrationDetails']={'station':'品川','prices':prices if prices is not None else [{'label':'早割1','amount':1300}],'currency':'JPY','basis':'early_bird_base_fee','checkedAt':'2026-12-02T09:00:00Z'}
 return h
def details(page,experience='first'):
 page.locator('#event-dec-one').check();page.locator('#to-details').click();page.locator('#name').fill('Synthetic polish participant');page.locator('#experience-'+experience).check()
def tags_keep_source_identity_and_price_is_legible(browser):
 for width in [320,390,1440]:
  h=harness();ctx,page,errors=h.new_page(browser,width=width,height=900);card=page.locator('label:has(#event-dec-one)')
  assert card.locator('.event-tag').all_text_contents()==['20代限定','初参加・初心者歓迎'],'conditions are not presented as readable individual labels'
  assert TITLE in page.locator('#event-dec-one').get_attribute('aria-label')
  amount=card.locator('.fee-amount');assert amount.inner_text()=='1,300円' and amount.is_visible()
  assert amount.evaluate('el=>Number(getComputedStyle(el).fontWeight)')>card.locator('.fee-label').evaluate('el=>Number(getComputedStyle(el).fontWeight)'), 'price hierarchy is flat'
  assert card.locator('.venue-note').bounding_box()['y']>=card.locator('.registration-terms').bounding_box()['y']+card.locator('.registration-terms').bounding_box()['height']-1
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
  page.screenshot(path=str(OUT/f'events-{width}.png'),full_page=True)
  details(page);assert page.locator('#selected-event .fee-amount').inner_text()=='1,300円'
  page.locator('#review-button').click();assert page.locator('#review-summary .summary-price .fee-amount').inner_text()=='1,300円'
  page.locator('#send-button').click();page.locator('#result').wait_for();assert h.posts[0]['entry.1834327533']==[TITLE]
  assert page.locator('#result-summary .summary-price .fee-amount').inner_text()=='1,300円'
  page.keyboard.press('Escape');page.screenshot(path=str(OUT/f'result-{width}.png'),full_page=True)
  assert not errors,errors;ctx.close()
def selected_price_and_all_age_amounts_remain_visible(browser):
 prices=[{'label':'20代早割チケット','amount':3500},{'label':'30代早割チケット','amount':4200}]
 h=harness(prices);ctx,page,errors=h.new_page(browser,width=320,height=900);page.locator('#event-dec-one').check()
 assert '3,500円' in page.locator('#selection-status').inner_text() and '4,200円' in page.locator('#selection-status').inner_text(),'selected summary omits price categories'
 assert page.locator('label:has(#event-dec-one) .fee-amount').all_text_contents()==['3,500円','4,200円']
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');assert not errors;ctx.close()
def result_prioritizes_line_without_claiming_storage_success(browser):
 for experience in ['first','returning']:
  for fail in [False,True]:
   h=harness();h.state['send_failure']=fail;ctx,page,errors=h.new_page(browser,width=390,height=900);details(page,experience);page.locator('#review-button').click();page.locator('#send-button').click();page.locator('#result').wait_for();page.keyboard.press('Escape')
   assert page.locator('.line-guide').bounding_box()['y']<page.locator('#result-summary').bounding_box()['y'],'LINE next action is buried below the full summary'
   assert page.locator('#line-link').is_visible() and page.locator('#line-link').get_attribute('href')=='https://lin.ee/vRZi9Rf'
   assert '受付完了' not in page.locator('#result-title').inner_text() and '保存完了' not in page.locator('#result-title').inner_text()
   if fail:assert '確認できません' in page.locator('#result-title').inner_text() and '再送せず' in page.locator('#result-message').inner_text()
   expected='初参加/参加希望' if experience=='first' else '参加希望'
   assert expected in page.locator('#result-line-guide').inner_text()
   if experience=='returning':assert '初参加/参加希望' not in page.locator('#result-line-guide').inner_text()
   assert not errors,errors;ctx.close()
def pending_unknown_and_zero_are_not_confused(browser):
 for prices,expected in [([],[]),([{'label':'早割1','amount':0}],['0円'])]:
  h=harness(prices);ctx,page,errors=h.new_page(browser);card=page.locator('label:has(#event-dec-one)')
  assert card.locator('.fee-amount').all_text_contents()==expected
  if not prices:assert '未確定' in card.inner_text()
  assert not errors;ctx.close()
 h=harness();h.state.update(catalog_pending=True,catalog_events=[dict(e) for e in h.state['events']]);h.state['events']=[{k:v for k,v in e.items() if k!='registrationDetails'} for e in h.state['events']]
 ctx,page,errors=h.new_page(browser);card=page.locator('label:has(#event-dec-one)');assert '確認中' in card.inner_text() and not card.locator('.fee-amount').count()
 h.release_catalogs();page.wait_for_function("document.querySelector('#public-events').getAttribute('aria-busy')==='false'");assert card.locator('.fee-amount').inner_text()=='1,300円';assert not errors;ctx.close()
def enlarged_controls_and_fees_fit_every_stage(browser):
 h=harness([{'label':'20代早割チケット','amount':1000000},{'label':'30代早割チケット','amount':4200}]);ctx,page,errors=h.new_page(browser,width=320,height=900)
 def enlarge_and_check():
  page.evaluate("""() => {
   const nodes=[...document.querySelectorAll('body,h1,h2,h3,p,span,small,strong,b,label,legend,dt,dd,button,input,a,li')].filter(el=>!el.dataset.polishEnlarged);
   const sizes=nodes.map(el=>[el,parseFloat(getComputedStyle(el).fontSize)]);
   for(const [el,size] of sizes){el.style.fontSize=(size*2)+'px';el.dataset.polishEnlarged='true';}
  }""")
  geometry=page.evaluate("""() => ({stage:['event-step','details','review','result'].find(id=>!document.getElementById(id).hidden),viewport:innerWidth,page:document.documentElement.scrollWidth,nodes:[...document.querySelectorAll('body *')].filter(el=>el.getClientRects().length&&!el.closest('.sr-only')&&el.tagName!=='INPUT'&&(el.getBoundingClientRect().right>innerWidth+1||(getComputedStyle(el).overflowX==='visible'&&el.scrollWidth>el.clientWidth+1))).slice(0,16).map(el=>({tag:el.tagName,cls:el.className,id:el.id,right:el.getBoundingClientRect().right,width:el.clientWidth,scroll:el.scrollWidth,min:getComputedStyle(el).minWidth,max:getComputedStyle(el).maxWidth,display:getComputedStyle(el).display,text:el.textContent.slice(0,35)}))})""")
  if geometry['page']>geometry['viewport']:page.screenshot(path=str(OUT/'enlarged-overflow.png'),full_page=True)
  rates=page.locator('.cancellation-rates')
  if rates.is_visible():
   box=rates.bounding_box();children=rates.locator(':scope > div').evaluate_all('els=>els.map(el=>el.getBoundingClientRect().toJSON())')
   assert all(child['right']<=box['x']+box['width']+1 for child in children),('cancellation percentages escape their group',box,children)
  assert geometry['page']<=geometry['viewport'],('large fee overflows with enlarged text',geometry)
  assert not page.locator('.fee-value').evaluate_all('els=>els.some(el=>el.getClientRects().length&&el.scrollWidth>el.clientWidth+1)'),'price digits escape their available width'
 enlarge_and_check();details(page);enlarge_and_check();page.locator('#review-button').click();enlarge_and_check();page.locator('#send-button').click();page.locator('#result').wait_for();page.keyboard.press('Escape');enlarge_and_check()
 assert not errors;ctx.close()
def meaningful_icon_only_condition_survives_cleanup(browser):
 h=harness();h.state['events'][0]['title']='【🔰】初心者向けボードゲーム会';ctx,page,errors=h.new_page(browser)
 assert page.locator('label:has(#event-dec-one) .event-tag').all_text_contents()==['🔰'],'a standalone meaningful condition disappeared'
 assert '【🔰】' in page.locator('#event-dec-one').get_attribute('aria-label');assert not errors;ctx.close()
def enlarged_multi_fee_selection_leaves_room_for_events(browser):
 h=harness([{'label':'20代早割チケット','amount':3500},{'label':'30代早割チケット','amount':4200}]);ctx,page,errors=h.new_page(browser,width=320,height=844);page.locator('#event-dec-one').check()
 page.evaluate("""() => {
  const nodes=[...document.querySelectorAll('body,h1,h2,h3,h4,p,span,small,strong,b,label,legend,dt,dd,button,input,a,li')];
  const sizes=nodes.map(el=>[el,parseFloat(getComputedStyle(el).fontSize)]);
  for(const [el,size] of sizes)el.style.fontSize=(size*2)+'px';
 }""")
 page.wait_for_timeout(100);actions=page.locator('.event-actions');box=actions.bounding_box();position=actions.evaluate('el=>getComputedStyle(el).position')
 assert position!='sticky' or box['height']<=422,('selected footer covers most of the screen',box)
 assert '3,500円' in page.locator('#selection-status').inner_text() and '4,200円' in page.locator('#selection-status').inner_text()
 page.set_viewport_size({'width':320,'height':1400});page.wait_for_function("getComputedStyle(document.querySelector('.event-actions')).position==='sticky'")
 assert not errors;ctx.close()
def full_status_replaces_money_at_every_stage(browser):
 for width in [320,390,1440]:
  h=harness();h.state['events'][0]['registrationDetails']['unavailable']=True
  ctx,page,errors=h.new_page(browser,width=width,height=900)
  card=page.locator('label:has(#event-dec-one)');status=card.locator('.fee-unavailable')
  assert status.inner_text()=='満席' and status.evaluate('el=>getComputedStyle(el).color')=='rgb(161, 53, 53)'
  assert not card.locator('.fee-amount').count() and 'LINE割' not in card.inner_text()
  page.locator('#event-dec-one').check();assert page.locator('#selection-status .fee-unavailable').inner_text()=='満席'
  page.locator('#to-details').click();assert page.locator('#selected-event .fee-unavailable').inner_text()=='満席'
  page.locator('#name').fill('Synthetic capacity participant');page.locator('#experience-returning').check();page.locator('#review-button').click()
  assert page.locator('#review-summary .fee-unavailable').inner_text()=='満席'
  assert not page.locator('#review-summary .fee-amount').count()
  page.locator('#send-button').click();page.locator('#result').wait_for()
  assert page.locator('#result-summary .fee-unavailable').inner_text()=='満席'
  assert not page.locator('#result-summary .fee-amount').count()
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors
  assert len(h.posts)==1;page.keyboard.press('Escape');page.screenshot(path=str(OUT/f'full-status-{width}.png'),full_page=True);ctx.close()
def availability_refresh_requires_reselection(browser):
 h=harness();ctx,page,errors=h.new_page(browser)
 page.locator('#event-dec-one').check();h.state['events'][0]['registrationDetails']['unavailable']=True
 page.locator('#refresh-events').click();page.wait_for_timeout(100)
 assert not page.locator('#event-dec-one').is_checked()
 assert page.locator('label:has(#event-dec-one) .fee-unavailable').inner_text()=='満席'
 page.locator('#event-dec-one').check();h.state['events'][0]['registrationDetails']['unavailable']=False
 page.locator('#refresh-events').click();page.wait_for_timeout(100)
 assert not page.locator('#event-dec-one').is_checked()
 assert page.locator('label:has(#event-dec-one) .fee-amount').inner_text()=='1,300円'
 assert not errors;ctx.close()
checks=[full_status_replaces_money_at_every_stage,availability_refresh_requires_reselection,tags_keep_source_identity_and_price_is_legible,selected_price_and_all_age_amounts_remain_visible,result_prioritizes_line_without_claiming_storage_success,pending_unknown_and_zero_are_not_confused,enlarged_controls_and_fees_fit_every_stage,meaningful_icon_only_condition_survives_cleanup,enlarged_multi_fee_selection_leaves_room_for_events]
failures=[]
with sync_playwright() as p:
 browser=launch_browser(p)
 for check in checks:
  try:check(browser);print('PASS',check.__name__)
  except Exception as e:failures.append((check.__name__,str(e)));print('FAIL',check.__name__,str(e))
 browser.close()
assert not failures,failures
