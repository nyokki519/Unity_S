"""Synthetic layout, text enlargement and keyboard/dialog quality checks."""
from pathlib import Path
import base64,json,os,shutil
from playwright.sync_api import sync_playwright
from registration_test_support import launch_browser, RegistrationHarness,EVENTS
OUT=Path(os.environ.get('QUALITY_SCREENSHOT_DIR','/tmp/unity-quality-check'));OUT.mkdir(parents=True,exist_ok=True)
LONG={**EVENTS[0],'id':'long-title','startsAt':'2026-12-10T05:00:00Z','title':('【20代限定】【初参加歓迎】コーヒーと読書でゆっくり交流するカフェ会 '+ 'ゆったりとお話を楽しむ交流の時間 '*16)[:295],'location':('東京都品川区のとても長い名前の会場で開催します。'*9)[:245]}

def magnify_text(page):
 page.evaluate('''() => {
  const nodes=[...document.querySelectorAll('body,h1,h2,h3,p,span,small,strong,b,label,legend,dt,dd,button,input,a,li')];
  const sizes=nodes.map(el=>[el,parseFloat(getComputedStyle(el).fontSize)]);
  for(const [el,size] of sizes)el.style.fontSize=(size*2)+'px';
 }''')
def clipping(page):
 return page.evaluate('''() => [...document.querySelectorAll('h1,h2,h3,button,.event-calendar,.event-calendar strong,.event-content strong,.event-location,.selected-choice,.month-filter')].filter(el=>el.getClientRects().length&&el.scrollWidth>el.clientWidth+1).map(el=>({tag:el.tagName,cls:el.className,id:el.id,width:el.clientWidth,scroll:el.scrollWidth,text:el.textContent.slice(0,45)}))''')
def normal_sizes_and_touch(browser):
 for width in [320,360,390,430,768,1024,1440]:
  h=RegistrationHarness();h.state['events'].append(dict(LONG));ctx,page,errors=h.new_page(browser,width=width,height=900)
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'page overflow {width}'
  heading=page.locator('h1').bounding_box();line=page.locator('h1').evaluate('el=>parseFloat(getComputedStyle(el).lineHeight)')
  assert heading['height']<=line+2,f'ordinary heading wrapped at {width}'
  assert not clipping(page),(width,clipping(page))
  targets=page.locator('button,header a,footer a,.event-option,.manual-choice,.choice-row label')
  for target in targets.all():
   if target.is_visible() and target.is_enabled():
    box=target.bounding_box();assert box['height']>=43.5,(width,target.inner_text(),box)
  if width in [320,390,1440]:page.screenshot(path=str(OUT/f'normal-{width}.png'),full_page=False)
  assert not errors,errors;ctx.close()
def enlarged_calendar(browser):
 h=RegistrationHarness();ctx,page,errors=h.new_page(browser,width=320,height=900)
 magnify_text(page);page.locator('#event-dec-one').scroll_into_view_if_needed();page.screenshot(path=str(OUT/'enlarged-calendar-320.png'),full_page=False)
 assert not clipping(page),clipping(page)
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 assert not errors,errors;ctx.close()
def selected_summary_stays_usable(browser):
 h=RegistrationHarness();h.state['events'].append(dict(LONG));ctx,page,errors=h.new_page(browser,width=390,height=844)
 page.locator('#event-long-title').check();magnify_text(page);page.screenshot(path=str(OUT/'enlarged-selected-390.png'),full_page=False)
 actions=page.locator('.event-actions');box=actions.bounding_box();position=actions.evaluate('el=>getComputedStyle(el).position')
 assert position!='sticky' or box['height']<422,('selected summary covers most of viewport',box)
 assert LONG['title'] in page.locator('#selection-status').inner_text(),'accessible selected name was discarded'
 assert not errors,errors;ctx.close()
def short_dialog_starts_with_context(browser):
 h=RegistrationHarness();h.state['claim']=True;ctx,page,errors=h.new_page(browser,width=320,height=480)
 page.locator('#event-dec-one').check();page.locator('#to-details').click();page.locator('#name').fill('Synthetic participant');page.locator('#experience-first').check();page.locator('#review-button').click();page.locator('#send-button').click();page.locator('#line-send-dialog').wait_for()
 page.screenshot(path=str(OUT/'dialog-short-320.png'),full_page=False)
 assert page.evaluate('document.activeElement.id')=='line-send-title','dialog opens scrolled to its action instead of its heading'
 title=page.locator('#line-send-title').bounding_box();dialog=page.locator('#line-send-dialog').bounding_box()
 assert title['y']>=dialog['y'] and title['y']+title['height']<=dialog['y']+dialog['height']
 page.keyboard.press('Tab');assert page.evaluate('document.activeElement.id')=='dialog-line-link'
 link=page.locator('#dialog-line-link').bounding_box();assert link['y']>=0 and link['y']+link['height']<=480
 page.keyboard.press('Tab');assert page.evaluate('document.activeElement.id')=='close-line-send'
 page.keyboard.press('Tab');assert page.evaluate('document.activeElement.id')=='dialog-line-link'
 page.keyboard.press('Escape');page.wait_for_function("document.activeElement.id==='line-link'",timeout=2000);assert not page.locator('#line-send-dialog').is_visible()
 assert page.evaluate('document.activeElement.id')=='line-link','Escape does not return to the main LINE action'
 assert not errors,errors;ctx.close()
def escape_returns_to_line_action(browser):
 h=RegistrationHarness();ctx,page,errors=h.new_page(browser)
 page.locator('#event-dec-one').check();page.locator('#to-details').click();page.locator('#name').fill('Synthetic participant');page.locator('#experience-returning').check();page.locator('#review-button').click();page.locator('#send-button').click();page.locator('#line-send-dialog').wait_for()
 page.keyboard.press('Escape');page.wait_for_function("document.activeElement.id==='line-link'",timeout=2000);assert page.evaluate('document.activeElement.id')=='line-link','Escape lost the next useful action'
 assert page.locator('#line-send-dialog').get_attribute('hidden') is not None
 assert not errors,errors;ctx.close()
def contrast_on_solid_surfaces(browser):
 h=RegistrationHarness();ctx,page,errors=h.new_page(browser)
 page.locator('#event-dec-one').check();page.locator('#to-details').click()
 colors=page.evaluate('''() => {
  const input=document.getElementById('name');
  const primary=document.getElementById('review-button');
  return {placeholder:[getComputedStyle(input,'::placeholder').color,getComputedStyle(input).backgroundColor],primary:[getComputedStyle(primary).color,getComputedStyle(primary).backgroundColor]};
 }''')
 def luminance(css):
  import re
  channels=[int(n)/255 for n in re.findall(r'\d+',css)[:3]]
  linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in channels]
  return sum(a*b for a,b in zip(linear,[.2126,.7152,.0722]))
 for name,(fg,bg) in colors.items():
  a,b=sorted([luminance(fg),luminance(bg)]);ratio=(b+.05)/(a+.05)
  assert ratio>=4.5,(name,round(ratio,2),fg,bg)
 assert not errors,errors;ctx.close()
def motion_and_forced_colors(browser):
 h=RegistrationHarness();ctx,page,errors=h.new_page(browser)
 assert page.locator('.event-option').first.evaluate('el=>getComputedStyle(el).transitionDuration')=='0s'
 page.emulate_media(forced_colors='active');page.locator('#event-dec-one').check()
 assert page.locator('.event-option:has(input:checked)').evaluate('el=>getComputedStyle(el).borderTopWidth')=='2px'
 assert not clipping(page),clipping(page)
 assert not errors,errors;ctx.close()
def title_qualifiers_preserve_identity(browser):
 h=RegistrationHarness()
 original='【20代限定】【初参加・初心者🔰歓迎】 ボードゲームカフェ会'
 h.state['events']=[{**EVENTS[0],'id':'qualified-one','title':original}]
 ctx,page,errors=h.new_page(browser)
 label=page.locator('.event-option:has(#event-qualified-one)')
 assert label.locator('.event-qualifiers').count()==1,'source qualifiers are not separated from the main title'
 assert label.locator('.event-content > strong').inner_text()=='ボードゲームカフェ会'
 assert '20代限定' in label.inner_text() and '初参加・初心者歓迎' in label.inner_text()  # decorative emoji is presentation-only
 assert original in page.locator('#event-qualified-one').get_attribute('aria-label')
 page.locator('#event-qualified-one').check();page.locator('#to-details').click()
 assert original in page.locator('#selected-event').inner_text()
 page.locator('#name').fill('Synthetic participant');page.locator('#experience-returning').check();page.locator('#review-button').click()
 assert original in page.locator('#review-summary').inner_text()
 page.locator('#send-button').click();page.locator('#result').wait_for()
 assert h.posts[0]['entry.1834327533']==[original]
 assert not errors,errors;ctx.close()
def unbroken_metadata_stays_inside_card(browser):
 h=RegistrationHarness();h.state['events']=[{**EVENTS[0],'id':'long-metadata','title':'VeryLongUnbrokenTitle'*14,'category':'UnbrokenCategory'*5,'location':'長い会場名'*45}]
 ctx,page,errors=h.new_page(browser,width=320,height=900)
 page.locator('#event-long-metadata').scroll_into_view_if_needed();page.screenshot(path=str(OUT/'unbroken-metadata-320.png'),full_page=False)
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),'long category escapes its event card'
 assert not clipping(page),clipping(page)
 assert not errors,errors;ctx.close()
def contrast_over_cafe_photo(browser):
 for width in [390,1440]:
  h=RegistrationHarness();ctx,page,errors=h.new_page(browser,width=width,height=900)
  for selector in ['.intro-lead','.intro-note p','.intro-caption','footer > span','footer a']:
   el=page.locator(selector)
   if not el.is_visible():continue
   foreground=el.evaluate('el=>getComputedStyle(el).color')
   el.evaluate("el=>el.style.color='transparent'")
   png=el.screenshot();el.evaluate("el=>el.style.removeProperty('color')")
   ratio=page.evaluate(r'''async ([encoded,color]) => {
    const image=new Image();image.src='data:image/png;base64,'+encoded;await image.decode();
    const canvas=document.createElement('canvas');canvas.width=image.width;canvas.height=image.height;
    const context=canvas.getContext('2d');context.drawImage(image,0,0);
    const pixels=context.getImageData(0,0,image.width,image.height).data;
    const lum=rgb=>rgb.map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((sum,v,i)=>sum+v*[.2126,.7152,.0722][i],0);
    let minimum=1;for(let i=0;i<pixels.length;i+=4)minimum=Math.min(minimum,lum([pixels[i],pixels[i+1],pixels[i+2]]));
    return (minimum+.05)/(lum(color.match(/\d+/g).slice(0,3).map(Number))+.05);
   }''',[base64.b64encode(png).decode(),foreground])
   print('photo contrast',width,selector,round(ratio,2))
   assert ratio>=4.5,(width,selector,round(ratio,2),foreground)
  assert not errors,errors;ctx.close()
tests=[normal_sizes_and_touch,enlarged_calendar,selected_summary_stays_usable,short_dialog_starts_with_context,escape_returns_to_line_action,contrast_on_solid_surfaces,motion_and_forced_colors,title_qualifiers_preserve_identity,unbroken_metadata_stays_inside_card,contrast_over_cafe_photo]
if os.environ.get('QUALITY_CASE'):tests=[t for t in tests if t.__name__==os.environ['QUALITY_CASE']]
failures=[]
with sync_playwright() as p:
 browser=launch_browser(p)
 for test in tests:
  try:test(browser);print('PASS',test.__name__)
  except AssertionError as e:failures.append((test.__name__,str(e)));print('FAIL',test.__name__,str(e))
 browser.close()
assert not failures,failures
