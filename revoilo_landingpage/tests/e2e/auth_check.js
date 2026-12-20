// Browser checks for the Revoilo sign-in pages (see auth_checklist.md). Run with Playwright's browser_run_code.
// Replace __EMAIL__, __PASSWORD__ and __KEY__ with the values auth_setup.setup() prints.
async (page) => {
  const BASE = 'http://admin.localhost:8070';
  const EMAIL = '__EMAIL__', PASSWORD = '__PASSWORD__', KEY = '__KEY__';
  const NEW_PASSWORD = PASSWORD + 'Nw2';
  const SHOTS = 'docs/client/2026-12-20';
  const results = [];
  const check = (name, ok, detail = '') => results.push(`${ok ? 'PASS' : 'FAIL'} ${name}${detail ? ' — ' + detail : ''}`);
  const browser = page.context().browser();
  const fresh = async (width = 1366) => {
    const ctx = await browser.newContext({viewport: {width, height: 860}});
    const p = await ctx.newPage();
    p.setDefaultTimeout(15000);
    return {ctx, p};
  };
  const msg = p => p.locator('.au-msg:visible').first().innerText().catch(() => '');
  const branded = async p => {
    const text = (await p.locator('body').innerText()).toLowerCase();
    const icon = await p.locator('link[rel="icon"]').getAttribute('href');
    return !/frappe|erpnext/.test(text) && icon === '/assets/revoilo_landingpage/images/favicon.ico';
  };
  const signIn = async (p, password) => {
    await p.fill('#login-email', EMAIL);
    await p.fill('#login-password', password);
    await p.click('#login-form button[type=submit]');
  };
  const open = [];
  try {
    // 1. Revoilo-only, Arabic and English.
    let {ctx, p} = await fresh(); open.push(ctx);
    await p.goto(BASE + '/login', {waitUntil: 'load'});
    const ar = await branded(p);
    await p.screenshot({path: `${SHOTS}/auth-login-ar-1366.png`});
    await p.goto(BASE + '/login?lang=en', {waitUntil: 'load'});
    const en = await branded(p) && (await p.locator('html').getAttribute('dir')) === 'ltr';
    await p.screenshot({path: `${SHOTS}/auth-login-en-1366.png`});
    check('1 login is Revoilo only (ar, en)', ar && en, `ar=${ar} en=${en}`);

    // 2. Wrong password → Arabic error, still on /login.
    await p.goto(BASE + '/login', {waitUntil: 'load'});
    await signIn(p, 'wrong-password-1');
    await p.waitForSelector('#login-msg:not([hidden])');
    const m2 = await msg(p);
    check('2 wrong password', m2 === 'البريد الإلكتروني أو كلمة المرور غير صحيحة.' && new URL(p.url()).pathname === '/login', m2);

    // 3. Right password with redirect-to=/app/lead → goes there, signed in.
    await p.goto(BASE + '/login?redirect-to=%2Fapp%2Flead', {waitUntil: 'load'});
    const nav3 = p.waitForRequest(r => r.isNavigationRequest() && !r.url().includes('/login'));
    await signIn(p, PASSWORD);
    const first3 = new URL((await nav3).url());
    const cookies3 = await ctx.cookies(BASE);
    const user3 = decodeURIComponent((cookies3.find(c => c.name === 'user_id') || {}).value || '');
    check('3 sign in + redirect-to', first3.pathname === '/app/lead' && user3 === EMAIL, `${first3.pathname} as ${user3}`);
    await ctx.close(); open.pop();

    // 4. redirect-to another host is never followed.
    ({ctx, p} = await fresh()); open.push(ctx);
    const outside = [];
    p.on('request', r => { if (!r.url().startsWith(BASE) && r.isNavigationRequest()) outside.push(r.url()); });
    await p.goto(BASE + '/login?redirect-to=' + encodeURIComponent('https://evil.example/x'), {waitUntil: 'load'});
    const nav4 = p.waitForRequest(r => r.isNavigationRequest() && !r.url().includes('/login'));
    await signIn(p, PASSWORD);
    const first4 = (await nav4).url();
    check('4 outside redirect ignored', first4.startsWith(BASE) && outside.length === 0, first4);
    await ctx.close(); open.pop();

    // 5. #signup → demo form.
    ({ctx, p} = await fresh()); open.push(ctx);
    await p.goto(BASE + '/login#signup');
    await p.waitForURL(u => u.hash === '#demo');
    check('5 signup goes to demo form', new URL(p.url()).pathname === '/' && new URL(p.url()).hash === '#demo', p.url());

    // 6. Reset link: mismatch, then set a new password, then sign in with it; the link can't be reused.
    await p.goto(BASE + '/update-password?key=' + KEY, {waitUntil: 'load'});
    const brand6 = await branded(p);
    await p.fill('#pw-new', NEW_PASSWORD); await p.fill('#pw-confirm', NEW_PASSWORD + 'x');
    await p.click('#pw-form button[type=submit]');
    const mm = await msg(p);
    await p.screenshot({path: `${SHOTS}/auth-update-password-ar.png`});
    await p.fill('#pw-confirm', NEW_PASSWORD);
    const nav6 = p.waitForNavigation({waitUntil: 'load'});
    await p.click('#pw-form button[type=submit]');
    await p.waitForSelector('#pw-msg.au-ok');
    const ok6 = await msg(p);
    await nav6;
    await ctx.close(); open.pop();
    ({ctx, p} = await fresh()); open.push(ctx);
    await p.goto(BASE + '/login', {waitUntil: 'load'});
    const nav6b = p.waitForRequest(r => r.isNavigationRequest() && !r.url().includes('/login'));
    await signIn(p, NEW_PASSWORD);
    await nav6b;
    const user6 = decodeURIComponent(((await ctx.cookies(BASE)).find(c => c.name === 'user_id') || {}).value || '');
    check('6 reset link sets password', brand6 && mm === 'كلمتا المرور غير متطابقتين.' && ok6.startsWith('تم حفظ') && user6 === EMAIL, `${mm} / ${ok6} / ${user6}`);

    // 7. Signed in: change password (wrong current password first).
    await p.goto(BASE + '/update-password?lang=en', {waitUntil: 'load'});
    const hasOld = await p.locator('#pw-old').count();
    await p.fill('#pw-old', 'not-my-password'); await p.fill('#pw-new', PASSWORD); await p.fill('#pw-confirm', PASSWORD);
    await p.click('#pw-form button[type=submit]');
    await p.waitForSelector('#pw-msg.au-error');
    const wrong7 = await msg(p);
    await p.fill('#pw-old', NEW_PASSWORD);
    await p.click('#pw-form button[type=submit]');
    await p.waitForSelector('#pw-msg.au-ok');
    const ok7 = await msg(p);
    check('7 change password signed in', hasOld === 1 && wrong7 === 'Your current password is incorrect.' && ok7.startsWith('Your new password'), `${wrong7} / ${ok7}`);
    await ctx.close(); open.pop();

    // 8. The used reset link is refused, with a way to ask for a new one.
    ({ctx, p} = await fresh()); open.push(ctx);
    await p.goto(BASE + '/update-password?key=' + KEY, {waitUntil: 'load'});
    await p.fill('#pw-new', NEW_PASSWORD + '9'); await p.fill('#pw-confirm', NEW_PASSWORD + '9');
    await p.click('#pw-form button[type=submit]');
    await p.waitForSelector('#pw-msg.au-error');
    const used = await msg(p);
    const linkShown = await p.locator('#pw-new-link').isVisible();
    check('8 used link refused', used.startsWith('رابط إعادة التعيين') && linkShown, used);

    // 9. Forgot password: neutral message (an address with no account).
    await p.goto(BASE + '/login#forgot', {waitUntil: 'load'});
    await p.fill('#forgot-email', 'nobody-lp@example.com');
    await p.click('#forgot-form button[type=submit]');
    await p.waitForSelector('#forgot-msg.au-ok');
    const m9 = await msg(p);
    await p.screenshot({path: `${SHOTS}/auth-forgot-ar.png`});
    check('9 forgot password', m9.startsWith('إذا كان هذا البريد مسجلًا'), m9);

    // 10. 404 in both languages.
    const r10 = await p.goto(BASE + '/no-such-page-lp', {waitUntil: 'load'});
    const ar10 = r10.status() === 404 && await branded(p) && (await p.locator('h1').innerText()) === 'الصفحة غير موجودة';
    await p.screenshot({path: `${SHOTS}/auth-404-ar.png`});
    const r10b = await p.goto(BASE + '/en/no-such-page-lp', {waitUntil: 'load'});
    const en10 = r10b.status() === 404 && (await p.locator('h1').innerText()) === 'Page not found';
    check('10 404 pages', ar10 && en10, `ar=${ar10} en=${en10}`);
    await ctx.close(); open.pop();

    // 11. Phone width: nothing wider than the screen.
    ({ctx, p} = await fresh(375)); open.push(ctx);
    const widths = [];
    for (const path of ['/login', '/login?lang=en', '/update-password?key=x', '/no-such-page-lp']) {
      await p.goto(BASE + path, {waitUntil: 'load'});
      widths.push(await p.evaluate(() => document.documentElement.scrollWidth));
      if (path === '/login') await p.screenshot({path: `${SHOTS}/auth-login-ar-375.png`});
    }
    check('11 phone width 375', widths.every(w => w === 375), widths.join(','));
  } catch (e) {
    check('script', false, String(e).slice(0, 300));
  } finally {
    for (const c of open) await c.close().catch(() => {});
  }
  return results.join('\n');
}
