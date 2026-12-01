"""Inline SVG output icons, priority overflow, menu access and pinned compatibility."""
from pathlib import Path
import runpy
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
f=runpy.run_path(str(ROOT/'tests/editor-fullscreen-080-browser.py'))
HTML,CSS,JS=(f[k] for k in ('HTML','CSS','JS'))
COMMANDS=[dict(id='previewReport', label='Print Preview', group='File', placement='Toolbar',iconName='printer',toolbarPriority=2,builtInCommand='preview'),
          *[dict(id='download'+fmt,label='Download '+fmt,group='Export',placement='Toolbar',iconName='file-'+fmt.lower(),toolbarPriority=2) for fmt in ('PDF','Excel','Word')],
          dict(id='signature',label='Signature',group='Insert',placement='Toolbar',icon='Sign',toolbarPriority=1,captureSelection=True),
          dict(id='ordinary',label='Ordinary',placement='Toolbar',icon='Other')]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
    for touch,theme in [(False,'light'),(True,'dark')]:
        page=browser.new_page(viewport={'width':1400,'height':900},has_touch=touch,color_scheme=theme)
        errors=[]
        page.on('pageerror',lambda err:errors.append(str(err)))
        page.set_content('<div id="host" style="width:1100px">'+HTML.replace('<!DOCTYPE html>','')+'</div>')
        page.evaluate('''()=>{const other=document.querySelector('#browser-test').cloneNode(true);other.id='other';document.body.append(other);window.calls=[];}''')
        page.add_style_tag(content=CSS);page.add_script_tag(content=JS)
        page.evaluate('''commands=>{AzuntEditor.mount('browser-test',{invokeMethodAsync:(...args)=>{calls.push(args);return Promise.resolve();}});AzuntEditor.setCommands('browser-test',commands);}''',COMMANDS)
        root=page.locator('#browser-test'); quick=root.locator('[data-quick-custom]'); buttons=quick.locator('button[data-toolbar-priority="2"]')
        assert buttons.count()==4 and buttons.locator('svg').count()==4
        assert buttons.all_text_contents()==['']*4
        assert root.locator('[data-pinned-toolbar]').count()==0
        assert page.locator('#other [data-quick-custom] button').count()==0
        assert quick.get_by_role('button',name='Signature').inner_text()=='Sign'
        height=quick.evaluate('e=>e.closest("[data-compact-quick]").getBoundingClientRect().height')
        for width in [1100,730,490,320,280,170,1100]:
            page.locator('#host').evaluate('(e,w)=>e.style.width=w+"px"',width);page.wait_for_timeout(70)
            count=sum(b.is_visible() for b in buttons.all())
            if width>=320: assert count==4,(width,theme,count)
            assert quick.evaluate('''e=>{const r=e.closest('[data-compact-quick]').getBoundingClientRect();return [...e.children].filter(b=>b.getClientRects().length).every(b=>b.getBoundingClientRect().right<=r.right+1)}'''),width
            assert root.locator('[data-pinned-toolbar]').count()==0
            assert quick.evaluate('e=>e.closest("[data-compact-quick]").getBoundingClientRect().height')==height
            if width==170:
                root.locator('[data-azunt-menu="more"]').click()
                assert root.locator('[data-menu-panel] [data-custom-command="downloadWord"]').is_visible()
                assert root.locator('[data-menu-panel] [data-command="preview"]').is_visible()
                page.keyboard.press('Escape')
            print('width',width,theme,'visible output icons',count)
        page.evaluate('AzuntEditor.setHtml("browser-test","<p>Edited report</p>")');page.wait_for_timeout(250)
        page.evaluate('calls.length=0')
        for fmt in ('PDF','Excel','Word'):
            quick.get_by_role('button',name='Download '+fmt).click()
        assert page.evaluate('calls.filter(c=>c[0]==="OnCustomCommand").map(c=>c[1])')==['downloadPDF','downloadExcel','downloadWord']
        quick.get_by_role('button',name='Download PDF').focus();page.keyboard.press('Enter')
        assert page.evaluate('calls.filter(c=>c[0]==="OnCustomCommand").at(-1)[1]')=='downloadPDF'
        with page.expect_popup() as info: quick.get_by_role('button',name='Print Preview').click()
        popup=info.value;popup.wait_for_selector('.az-azunt-print-page');assert 'Edited report' in popup.locator('.az-azunt-print-page').inner_text();popup.close()
        assert not page.evaluate('calls.some(c=>c[1]==="previewReport")')
        assert page.evaluate('AzuntEditor.getHtml("browser-test")')=='<p>Edited report</p>'
        root.locator('[data-azunt-menu="export"]').click()
        assert root.locator('[data-menu-panel] [data-custom-command="downloadPDF"]').inner_text()=='Download PDF'
        page.keyboard.press('Escape')
        root.locator('[data-quick-command="fullscreen"]').click();assert buttons.count()==4;page.keyboard.press('Escape')
        page.evaluate('AzuntEditor.setToolbarMode("browser-test","Classic")');assert root.locator('[data-classic-custom] button svg').count()==4
        page.evaluate('AzuntEditor.setToolbarMode("browser-test","Compact")')
        # Switching layout does not replace content; old pinned row remains an option.
        page.evaluate('commands=>AzuntEditor.setCommands("browser-test",commands.map(c=>({...c,placement:c.toolbarPriority===2?"PinnedToolbar":c.placement})))',COMMANDS)
        assert root.locator('[data-pinned-toolbar] button').all_text_contents()==['Print Preview','Download PDF','Download Excel','Download Word']
        page.evaluate('commands=>AzuntEditor.setCommands("browser-test",commands)',COMMANDS)
        assert root.locator('[data-pinned-toolbar]').count()==0 and buttons.count()==4
        assert page.evaluate('AzuntEditor.getHtml("browser-test")')=='<p>Edited report</p>'
        # Unrecognized icon strings are not injected as markup; existing text icon API works.
        page.evaluate('''()=>AzuntEditor.registerCommand({id:'unknown',label:'Unknown',iconName:'<svg onload=alert(1)>',icon:'Test',placement:'Toolbar',execute:()=>{}},'other')''')
        other=page.locator('#other [data-quick-custom] button');assert other.inner_text()=='Test' and other.locator('svg').count()==0
        assert not errors,errors
        page.close()
    browser.close()
print('PASS: inline icons; priority; native preview; keyboard; menu fallback; Classic; switching; isolation')
