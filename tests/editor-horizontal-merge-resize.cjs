const {chromium}=require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH});
  try {
    const page=await browser.newPage({viewport:{width:1160,height:900}});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.setContent(fs.readFileSync('tests/editor-adaptive-browser.html','utf8'));
    await page.addStyleTag({path:'src/Azunt.Editor/wwwroot/css/azunt-editor.css'});
    await page.addScriptTag({path:'src/Azunt.Editor/wwwroot/js/azunt-editor.js'});
    const set=h=>page.evaluate(h=>AzuntEditor.setHtml('browser-test',h),h);
    const html=()=>page.evaluate(()=>AzuntEditor.getHtml('browser-test'));
    const canvas=page.locator('#browser-test .az-azunt-editor-canvas');
    const cell=canvas.getByText('Alpha',{exact:true});
    const grip=page.locator('#browser-test [data-table-column-handle]');
    const normal='<tr><td>Alpha</td><td>Beta</td><td>Gamma</td><td>Delta</td></tr>';
    const full='<tr><td colspan="4">Summary</td></tr>';
    const partial='<tr><td colspan="2">Pair</td><td>C</td><td>D</td></tr>';
    async function edge(row=false){
      const r=await cell.boundingBox();
      await page.mouse.move(r.x+r.width/2,r.y+r.height/2);
      await page.mouse.move(r.x+(row?r.width/2:r.width-2),r.y+(row?r.height-2:r.height/2));
    }
    async function drag(row=false,cancel=false){
      const r=await cell.boundingBox();
      await edge(row);
      assert.equal(await grip.getAttribute('data-resize-axis'),row?'row':'column');
      await page.mouse.down();
      await page.mouse.move(r.x+(row?r.width/2:r.width+38),r.y+(row?r.height+38:r.height/2),{steps:5});
      if(cancel) await page.keyboard.press('Escape');
      await page.mouse.up();
    }
    for(const rows of [normal,normal+full,normal+partial+full,full+normal,partial+normal]){
      await set('<table style="width:100%">'+rows+'</table>');
      await cell.click();
      const before=await html(), initial=await cell.boundingBox();
      await drag(false,true);
      assert.equal(await html(),before);
      await drag();
      const saved=await html();
      const check=async()=>assert.ok(Math.abs((await cell.boundingBox()).width-initial.width-40)<2,saved);
      await check();
      if(rows.includes(full)) assert.equal(await canvas.getByText('Summary').evaluate(c=>c.style.width),'100%');
      await page.keyboard.press('Control+z');
      assert.equal(await html(),before);
      await page.keyboard.press('Control+y');
      await check();
      await set(saved);
      await check();
      await drag(true);
      assert.ok((await cell.boundingBox()).height>initial.height+35);
    }
    for(const rows of [normal+'<tr><td colspan="3">Short</td></tr>',normal.replace('<td>Beta','<td rowspan="2">Beta')+'<tr><td>A</td><td>B</td><td>C</td></tr>',partial.replace('Pair','Alpha')]){
      await set('<table>'+rows+'</table>');
      await edge();
      assert.ok(await grip.isHidden());
    }
    assert.deepEqual(errors,[]);
    console.log('PASS column and row drag, horizontal spans, cancel, undo/redo, reload and unsupported grids');
  } finally { await browser.close(); }
})();
