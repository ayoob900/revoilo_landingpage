// In-page editor checks (see editor_checklist.md). Run with Playwright's browser_run_code.
// Set SID to an Administrator session id first. Reset content before and after with reset.py.
async (page) => {
  const SID = '__SID__';
  const BASE = 'http://admin.localhost:8070';
  const results = [];
  const check = (name, ok, detail = '') => results.push(`${ok ? 'PASS' : 'FAIL'} ${name}${detail ? ' — ' + detail : ''}`);
  const browser = page.context().browser();

  const guest = await browser.newContext();
  const g = await guest.newPage();
  const admin = await browser.newContext();
  const a = await admin.newPage();
  await a.goto(`${BASE}/app?sid=${SID}`);

  const text = async (p, sel) => (await p.locator(sel).first().innerText()).trim();
  const edit = async (p, url) => {
    await p.goto(BASE + url, {waitUntil: 'networkidle'});
    await p.waitForSelector('#lp-editor-bar', {timeout: 5000});
    await p.click('#lp-editor-bar [data-act=edit]');
    await p.waitForSelector('body.lp-editing');
  };
  const setText = async (p, sel, value) => {
    await p.locator(sel).first().evaluate((el, v) => { el.focus(); el.innerText = v; el.dispatchEvent(new InputEvent('input', {bubbles: true})); }, value);
  };
  const save = async (p, expectReload = true) => {
    if (expectReload) {
      await Promise.all([p.waitForNavigation({waitUntil: 'load'}), p.click('#lp-editor-bar [data-act=save]')]);
    } else {
      await p.click('#lp-editor-bar [data-act=save]');
      await p.waitForFunction(() => !document.querySelector('#lp-editor-bar [data-act=save]').disabled && document.getElementById('lp-editor-msg').classList.contains('lp-ed-error'));
    }
  };
  try {
    // 1. Guest: nothing editor-related.
    const requested = [];
    g.on('request', r => { if (r.url().includes('editor.js')) requested.push(r.url()); });
    await g.goto(BASE + '/', {waitUntil: 'networkidle'});
    check('1 guest sees no bar', (await g.locator('#lp-editor-bar').count()) === 0 && requested.length === 0);

    // 2. Admin edits the hero title.
    await edit(a, '/');
    await setText(a, '[data-k="hero.title"]', 'عنوان تجريبي');
    await save(a);
    const adminTitle = await text(a, '[data-k="hero.title"]');
    await g.goto(BASE + '/', {waitUntil: 'networkidle'});
    check('2 edit + save', adminTitle === 'عنوان تجريبي' && (await text(g, '[data-k="hero.title"]')) === 'عنوان تجريبي', adminTitle);

    // 3. Paste HTML → plain text.
    await edit(a, '/');
    await a.locator('[data-k="hero.badge"]').evaluate(el => {
      el.focus();
      const range = document.createRange(); range.selectNodeContents(el);
      const sel = getSelection(); sel.removeAllRanges(); sel.addRange(range);
      const dt = new DataTransfer();
      dt.setData('text/html', '<b>bold</b> text'); dt.setData('text/plain', 'bold text');
      el.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true}));
    });
    await save(a);
    const badgeHtml = await a.locator('[data-k="hero.badge"]').innerHTML();
    check('3 paste is plain text', badgeHtml.trim() === 'bold text', badgeHtml);

    // 4. FAQ add + remove.
    await edit(a, '/');
    const before = await a.locator('[data-list="faq.items"] > [data-item]').count();
    await a.click('.lp-ed-add[data-for="faq.items"]');
    await setText(a, '[data-list="faq.items"] > [data-item]:last-child [data-f="q"]', 'سؤال جديد؟');
    await setText(a, '[data-list="faq.items"] > [data-item]:last-child [data-f="a"]', 'جواب جديد.');
    await a.locator('[data-list="faq.items"] > [data-item]').first().locator('.lp-ed-remove').click();
    await save(a);
    const after = await a.locator('[data-list="faq.items"] > [data-item]').count();
    const lastQ = await text(a, '[data-list="faq.items"] > [data-item]:last-child [data-f="q"]');
    check('4 list add/remove', after === before && lastQ === 'سؤال جديد؟', `${before} → ${after}, last="${lastQ}"`);

    // 5. Price.
    await edit(a, '/');
    await setText(a, '[data-k="plans.starter.price"]', '$19.99');
    await save(a);
    const arPrice = await text(a, '[data-k="plans.starter.price"]');
    await a.goto(BASE + '/en', {waitUntil: 'networkidle'});
    const enPrice = await text(a, '[data-k="plans.starter.price"]');
    await edit(a, '/');
    await setText(a, '[data-k="plans.starter.price"]', '');
    await save(a, false);
    const msg = await text(a, '#lp-editor-msg');
    const marked = await a.locator('[data-k="plans.starter.price"]').evaluate(el => el.classList.contains('lp-ed-invalid'));
    await a.goto(BASE + '/', {waitUntil: 'networkidle'});
    const kept = await text(a, '[data-k="plans.starter.price"]');
    check('5 price text', arPrice === '$19.99' && enPrice === '$16.99' && kept === '$19.99' && msg.length > 0, `ar=${arPrice} en=${enPrice} kept=${kept} msg=${msg}`);
    // 9. The error names no internal key and points at the field.
    check('9 readable error on the field', msg === 'هذا الحقل لا يمكن أن يكون فارغًا' && marked, `msg=${msg} marked=${marked}`);

    // 6. Bad LinkedIn URL.
    await edit(a, '/');
    await a.click('#lp-editor-bar [data-act=links]');
    await a.fill('#lp-editor-panel input[name=linkedin]', 'https://evil.com/x');
    await setText(a, '[data-k="hero.note"]', 'لا يجب أن يُحفظ');
    await save(a, false);
    const msg6 = await text(a, '#lp-editor-msg');
    await g.goto(BASE + '/', {waitUntil: 'networkidle'});
    const hidden = await g.locator('[data-social=linkedin]').evaluate(el => el.hidden);
    const note = await text(g, '[data-k="hero.note"]');
    check('6 bad link rejected', hidden && note !== 'لا يجب أن يُحفظ' && msg6.startsWith('رابط LinkedIn'), msg6);

    // 7. Privacy section body.
    await edit(a, '/privacy');
    await a.locator('[data-list="sections"] > [data-item]').first().locator('[data-f="body"]').evaluate(el => {
      el.focus(); el.innerHTML = '<p>فقرة أولى.</p><p>فقرة ثانية.</p>'; el.dispatchEvent(new InputEvent('input', {bubbles: true}));
    });
    await save(a);
    const paras = await a.locator('[data-list="sections"] > [data-item]').first().locator('[data-f="body"] p').allInnerTexts();
    const updated = await text(a, '[data-last-updated]');
    const months = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر'];
    const d = new Date();
    const today = `${d.getDate()} ${months[d.getMonth()]} ${d.getFullYear()}`;
    check('7 legal body + last updated', paras.join('|') === 'فقرة أولى.|فقرة ثانية.' && updated === today, `${paras.join('|')} / ${updated}`);

    // 10. Enter does nothing in a one-line field (hero.lead); FAQ answers still take it.
    await edit(a, '/');
    // The caret goes to the end of the text itself (the End key stops at the end of a wrapped line).
    const caretEnd = loc => loc.evaluate(el => {
      el.focus(); const r = document.createRange(); r.selectNodeContents(el); r.collapse(false);
      const s = getSelection(); s.removeAllRanges(); s.addRange(r);
    });
    await caretEnd(a.locator('[data-k="hero.lead"]'));
    await a.keyboard.press('Enter'); await a.keyboard.type('X');
    const lead = await a.locator('[data-k="hero.lead"]').innerText();
    const ans = a.locator('[data-list="faq.items"] > [data-item]').first().locator('[data-f="a"]');
    await caretEnd(ans); await a.keyboard.press('Enter'); await a.keyboard.type('Y');
    const ansText = await ans.innerText();
    check('10 Enter only where breaks show', !lead.includes('\n') && lead.endsWith('X') && ansText.includes('\n'), JSON.stringify([lead.slice(-20), ansText.slice(-20)]));

    // 11. Screenshot alt text is editable in "Other text".
    await edit(a, '/');
    await a.click('#lp-editor-bar [data-act=texts]');
    const altInput = a.locator('#lp-editor-panel label', {hasText: 'وصف الصورة 1'}).locator('input');
    const altRows = await a.locator('#lp-editor-panel label', {hasText: 'وصف الصورة'}).count();
    await altInput.fill('وصف جديد للقطة الأولى');
    await save(a);
    const alt = await a.locator('[data-list="shots.items"] > [data-item]').first().locator('[data-f="alt"]').getAttribute('alt');
    check('11 screenshot alt editable', altRows === 2 && alt === 'وصف جديد للقطة الأولى', `rows=${altRows} alt=${alt}`);

    // 8. Phone width.
    await a.setViewportSize({width: 375, height: 812});
    await edit(a, '/');
    const bar = await a.locator('#lp-editor-bar').boundingBox();
    await a.locator('#demoForm button[type=submit]').scrollIntoViewIfNeeded();
    const btn = await a.locator('#demoForm button[type=submit]').boundingBox();
    const overlap = btn.y + btn.height > bar.y && btn.y < bar.y + bar.height;
    check('8 phone bar', bar.width <= 375 && !overlap, `bar=${JSON.stringify(bar)} btn=${JSON.stringify(btn)}`);
  } catch (e) {
    check('script', false, String(e).slice(0, 300));
  } finally {
    await guest.close(); await admin.close();
  }
  return results.join('\n');
}
