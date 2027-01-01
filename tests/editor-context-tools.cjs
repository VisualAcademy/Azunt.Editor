const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });
  try {
    const page = await browser.newPage({ viewport: { width: 1200, height: 900 } });
    page.setDefaultTimeout(3000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.setContent(fs.readFileSync('tests/editor-adaptive-browser.html', 'utf8'));
    await page.addStyleTag({ path: 'src/Azunt.Editor/wwwroot/css/azunt-editor.css' });
    await page.addScriptTag({ path: 'src/Azunt.Editor/wwwroot/js/azunt-editor.js' });
    const root = page.locator('#browser-test');
    const canvas = root.locator('.az-azunt-editor-canvas');
    const popup = root.locator('[data-context-tools]');
    const image = '<img width="32" height="32" alt="Test" src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=">';
    await page.evaluate(img => AzuntEditor.setHtml('browser-test',
      '<table><tbody><tr><td>Alpha</td><td>' + img + '</td></tr></tbody></table><p>' + img + '</p>'), image);
    const html = () => page.evaluate(() => AzuntEditor.getHtml('browser-test'));
    const original = await html();
    const settings = (table, img) => page.evaluate(([t, i]) => AzuntEditor.setContextTools('browser-test', t, i), [table, img]);
    const cell = canvas.getByText('Alpha', { exact: true });
    await cell.click();
    assert.ok(await popup.getByText('+Row').isVisible(), 'Legacy markup shows table tools');
    await settings(false, true);
    assert.ok(await popup.isHidden(), 'An open table popup closes immediately');
    await cell.click();
    assert.ok(await popup.isHidden());
    assert.ok(await root.locator('[data-azunt-menu="table"]').isVisible());
    await canvas.locator('img').last().click();
    assert.ok(await popup.getByText('Original size').isVisible(), 'Standalone image keeps its popup');
    await settings(true, false);
    assert.ok(await popup.isHidden());
    await canvas.locator('img').first().click();
    assert.ok(await popup.isHidden(), 'Nested image does not reopen table tools');
    await cell.click();
    assert.ok(await popup.getByText('+Row').isVisible());
    await settings(false, false);
    assert.ok(await popup.isHidden());
    await canvas.locator('img').first().click();
    assert.ok(await popup.isHidden());
    await settings(true, true);
    assert.ok(await popup.getByText('Original size').isVisible(), 'Restore on the current image');
    assert.equal(await html(), original);
    assert.deepEqual(errors, []);
    console.log('Context tool visibility and HTML preservation passed.');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
