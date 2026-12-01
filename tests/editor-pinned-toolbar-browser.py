"""Opt-in pinned actions, native popup, interop dispatch and legacy toolbar isolation."""
from pathlib import Path
import os
import runpy
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
fixture = runpy.run_path(str(ROOT / 'tests/editor-fullscreen-080-browser.py'))
HTML, CSS, JS = (fixture[k] for k in ('HTML', 'CSS', 'JS'))
COMMANDS = [
    dict(id='previewReport', label='Print Preview', group='File', placement='PinnedToolbar', builtInCommand='preview'),
    *[dict(id='download'+fmt, label='Download '+fmt, group='Export', placement='PinnedToolbar') for fmt in ('PDF', 'Excel', 'Word')],
    dict(id='editAction', label='Edit action', group='Insert', placement='Toolbar', icon='Edit', requiresEdit=True),
    dict(id='menuAction', label='Menu action', group='Tools', placement='Menu'),
]

with sync_playwright() as p:
    args = dict(headless=True, args=['--no-sandbox', '--disable-dev-shm-usage'])
    executable = os.getenv('AZUNT_TEST_CHROMIUM') or ('/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None)
    if executable: args['executable_path'] = executable
    browser = p.chromium.launch(**args)
    for touch, theme in [(False, 'light'), (True, 'dark')]:
        page = browser.new_page(viewport={'width': 1280, 'height': 900}, has_touch=touch, color_scheme=theme)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.set_content('<div id="host" style="width:960px">'+HTML.replace('<!DOCTYPE html>', '')+'</div>')
        page.evaluate('''() => {const copy=document.querySelector('#browser-test').cloneNode(true);
          copy.id='other'; document.body.append(copy); window.calls=[];}''')
        page.add_style_tag(content=CSS)
        page.add_script_tag(content=JS)
        page.evaluate('''commands=>{AzuntEditor.mount('browser-test',{invokeMethodAsync:(...args)=>{calls.push(args);return Promise.resolve();}});
          AzuntEditor.setCommands('browser-test',commands);}''', COMMANDS)
        root = page.locator('#browser-test')
        pinned = root.locator('[data-pinned-toolbar]')
        buttons = pinned.locator('button')
        assert buttons.all_text_contents() == ['Print Preview','Download PDF','Download Excel','Download Word']
        assert page.locator('#other [data-pinned-toolbar]').count() == 0
        assert root.locator('[data-quick-custom] [data-custom-command="editAction"]').is_visible()
        before = page.evaluate('AzuntEditor.getHtml("browser-test")')
        assert pinned.evaluate('row=>[...row.children].every(b=>b.type==="button")')
        for width in [960, 710, 490, 280, 170, 960]:
            page.locator('#host').evaluate('(e,w)=>e.style.width=w+"px"', width)
            page.wait_for_timeout(60)
            assert all(b.is_visible() for b in buttons.all()), width
            assert pinned.evaluate('''row=>[...row.children].every(b=>{const r=b.getBoundingClientRect(),p=row.getBoundingClientRect();return r.right<=p.right+1&&r.left>=p.left-1&&r.bottom<=p.bottom+1;})'''), width
        for fmt in ['PDF','Excel','Word']:
            pinned.get_by_role('button', name='Download '+fmt).click()
        assert page.evaluate('calls.filter(c=>c[0]==="OnCustomCommand").map(c=>c[1])') == ['downloadPDF','downloadExcel','downloadWord']
        assert page.evaluate('AzuntEditor.getHtml("browser-test")') == before
        # Keyboard focus and activation retain the toolbar's content-first behavior.
        pinned.get_by_role('button', name='Download Excel').focus()
        page.keyboard.press('Enter')
        assert page.evaluate('calls.filter(c=>c[0]==="OnCustomCommand").at(-1)[1]') == 'downloadExcel'
        # Existing native popup uses current HTML/page settings, no server callback.
        page.evaluate('calls.length=0;AzuntEditor.setHtml("browser-test","<p>Edited report</p>")')
        page.wait_for_timeout(300)
        page.evaluate('calls.length=0')
        with page.expect_popup() as popup_info:
            pinned.get_by_role('button', name='Print Preview').click()
        popup = popup_info.value
        popup.wait_for_selector('.az-azunt-print-page')
        assert 'Edited report' in popup.locator('.az-azunt-print-page').inner_text()
        assert popup.evaluate('window.opener === null')
        assert not page.evaluate('calls.some(c=>c[0]==="OnCustomCommand")')
        popup.close()
        # Menu fallback still reaches the same callback; native File entries are not duplicated.
        root.locator('[data-azunt-menu="export"]').click()
        root.locator('[data-menu-panel] [data-custom-command="downloadPDF"]').click()
        assert page.evaluate('calls.some(c=>c[0]==="OnCustomCommand"&&c[1]==="downloadPDF")')
        root.locator('[data-azunt-menu="file"]').click()
        assert root.locator('[data-menu-panel] [data-command="preview"]').count() == 1
        assert root.locator('[data-menu-panel] [data-custom-command="previewReport"]').count() == 0
        page.keyboard.press('Escape')
        # Existing mode/fullscreen transitions and toolbar replacement preserve the row exactly once.
        root.locator('[data-quick-command="fullscreen"]').click()
        assert buttons.count()==4 and buttons.first.is_visible()
        page.keyboard.press('Escape')
        page.evaluate('AzuntEditor.setToolbarMode("browser-test","Classic")')
        assert buttons.count()==4 and buttons.first.is_visible()
        assert root.locator('[data-classic-custom] [data-custom-command="downloadPDF"]').count()==0
        page.evaluate('AzuntEditor.setMode("browser-test","View")')
        assert not buttons.first.is_visible()
        page.evaluate('AzuntEditor.setMode("browser-test","Edit"); AzuntEditor.setToolbarMode("browser-test","Compact")')
        assert pinned.count()==1 and buttons.count()==4 and buttons.first.is_visible()
        assert page.evaluate('AzuntEditor.getHtml("browser-test")') == '<p>Edited report</p>'
        # Atomic invalid native action, then removal; JavaScript registration stays per editor.
        for bad in [dict(id='bad', label='Bad', placement='PinnedToolbar', builtInCommand='bold'), dict(id='bad',label='Bad',placement='Toolbar',builtInCommand='preview'),dict(id='bad',label='Bad',placement='PinnedToolbar',builtInCommand='print',captureSelection=True)]:
            assert page.evaluate('''bad=>{try{AzuntEditor.setCommands('browser-test',[bad]);return false;}catch{return true;}}''', bad)
            assert buttons.count()==4
        # Read-only Edit permits output, but not editing or selection commands.
        page.evaluate('''commands=>{const root=document.getElementById('browser-test');
          AzuntEditor.unmount('browser-test');root.dataset.readOnly='true';
          AzuntEditor.mount('browser-test',{invokeMethodAsync:(...args)=>{calls.push(args);return Promise.resolve();}});
          AzuntEditor.setCommands('browser-test',[...commands,{id:'pinnedEdit',label:'Pinned edit',placement:'PinnedToolbar',requiresEdit:true}]);}''', COMMANDS)
        assert pinned.get_by_role('button',name='Pinned edit').is_disabled()
        assert pinned.get_by_role('button',name='Print Preview').is_enabled()
        assert pinned.get_by_role('button',name='Download PDF').is_enabled()
        page.evaluate('AzuntEditor.setCommands("browser-test",[])')
        assert pinned.count()==0
        page.evaluate('''()=>{AzuntEditor.registerCommand({id:'jsAction',label:'Localized action',placement:'PinnedToolbar',execute:()=>window.jsCalled=true},'other');}''')
        page.locator('#other [data-pinned-toolbar] button').click()
        assert page.evaluate('window.jsCalled')
        assert pinned.count()==0
        page.evaluate('AzuntEditor.unregisterCommand("jsAction","other")')
        assert page.locator('#other [data-pinned-toolbar]').count()==0
        assert not errors, errors
        print('PASS:', 'touch/dark' if touch else 'desktop/light', '170–960px; native preview; callbacks; menu; fullscreen; modes; isolation; validation; removal')
        page.close()
    browser.close()
