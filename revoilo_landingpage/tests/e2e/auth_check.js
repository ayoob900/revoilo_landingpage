// Browser checks for the Revoilo sign-in pages (see auth_checklist.md). Run with Playwright's browser_run_code.
// Replace __EMAIL__ and __PASSWORD__ with the values auth_setup.setup() prints.
async (page) => {
  const BASE = 'http://admin.localhost:8070';
  const EMAIL = '__EMAIL__', PASSWORD = '__PASSWORD__';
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

    // 3b. No redirect-to → the page the server's sign-in answer names (redirect_to, else home_page).
    ({ctx, p} = await fresh()); open.push(ctx);
    await p.goto(BASE + '/login', {waitUntil: 'load'});
    const answer = p.waitForResponse(r => r.url().endsWith('/api/method/login'));
    const nav3b = p.waitForRequest(r => r.isNavigationRequest() && !r.url().includes('/login'));
    await signIn(p, PASSWORD);
    const d3b = await (await answer).json();
    const want = d3b.redirect_to || ('/' + String(d3b.home_page || '').replace(/^\/+/, ''));
    const got = new URL((await nav3b).url()).pathname;
    check('3b lands on the user\'s home page', got === want, `got ${got}, answer ${JSON.stringify({redirect_to: d3b.redirect_to, home_page: d3b.home_page})}`);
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

    // 5. Sign-in only: #forgot and #signup show the sign-in form; /update-password goes to /login.
    ({ctx, p} = await fresh()); open.push(ctx);
    const only = [];
    for (const path of ['/login#forgot', '/login#signup', '/update-password?key=x']) {
      await p.goto(BASE + path, {waitUntil: 'load'});
      only.push(new URL(p.url()).pathname === '/login' && await p.locator('#login-form').isVisible()
        && (await p.locator('[data-view="forgot"], a[href*="forgot"], a[href*="signup"]').count()) === 0);
    }
    check('5 sign-in only', only.every(Boolean), only.join(','));

    // 6. 404 in both languages.
    const r10 = await p.goto(BASE + '/no-such-page-lp', {waitUntil: 'load'});
    const ar10 = r10.status() === 404 && await branded(p) && (await p.locator('h1').innerText()) === 'الصفحة غير موجودة';
    await p.screenshot({path: `${SHOTS}/auth-404-ar.png`});
    const r10b = await p.goto(BASE + '/en/no-such-page-lp', {waitUntil: 'load'});
    const en10 = r10b.status() === 404 && (await p.locator('h1').innerText()) === 'Page not found';
    check('6 404 pages', ar10 && en10, `ar=${ar10} en=${en10}`);
    await ctx.close(); open.pop();

    // 7. Phone width: nothing wider than the screen.
    ({ctx, p} = await fresh(375)); open.push(ctx);
    const widths = [];
    for (const path of ['/login', '/login?lang=en', '/no-such-page-lp']) {
      await p.goto(BASE + path, {waitUntil: 'load'});
      widths.push(await p.evaluate(() => document.documentElement.scrollWidth));
      if (path === '/login') await p.screenshot({path: `${SHOTS}/auth-login-ar-375.png`});
    }
    check('7 phone width 375', widths.every(w => w === 375), widths.join(','));
    await ctx.close(); open.pop();

    // 8. Two-factor answers (faked, as 2FA is off on the site): text in the page's language, and a way back.
    ({ctx, p} = await fresh()); open.push(ctx);
    let answers = [];
    await p.route('**/api/method/login', route => {
      const [status, body] = answers.shift();
      route.fulfill({status, contentType: 'application/json', body: JSON.stringify(body)});
    });
    const attempt = async (...list) => {
      answers = list;
      await p.goto(BASE + '/login', {waitUntil: 'load'});
      await p.fill('#login-email', 'x@example.com'); await p.fill('#login-password', 'whatever-1');
      await p.click('#login-form button[type=submit]');
      await p.waitForTimeout(300);
    };
    const visible = async () => (await p.locator('[data-view]:visible').getAttribute('data-view'));
    await attempt([200, {verification: {method: 'OTP App', setup: true}, tmp_id: 't1'}]);
    const a8 = [await visible(), await p.locator('#code-lead').innerText()];
    await attempt([200, {verification: {method: 'SMS', setup: false, prompt: false}, tmp_id: 't2'}]);
    const b8 = [await visible(), await msg(p)];
    await attempt([200, {verification: {method: 'OTP App', setup: false}, tmp_id: 't3'}]);
    const c8 = [await visible(), await msg(p)];
    await attempt([200, {verification: {method: 'Email', setup: true, prompt: 'Verification code has been sent to your registered email address.'}, tmp_id: 't4'}]);
    const d8 = [await visible(), await p.locator('#code-lead').innerText()];
    answers = [[500, {exc_type: 'ExpiredLoginException'}]];
    await p.fill('#code-input', '123456'); await p.click('#code-form button[type=submit]');
    await p.waitForTimeout(300);
    const e8 = [await visible(), await msg(p)];
    const ok8 = a8[0] === 'code' && a8[1] === 'أدخل الرمز الظاهر في تطبيق المصادقة.'
      && b8[0] === 'login' && b8[1] === 'تعذّر إرسال رمز التحقق. حاول مرة أخرى أو تواصل مع مسؤول النظام.'
      && c8[0] === 'login' && c8[1] === 'التحقق بخطوتين غير مُعدّ لحسابك. تواصل مع مسؤول النظام.'
      && d8[0] === 'code' && d8[1] === 'أرسلنا رمز التحقق إلى بريدك الإلكتروني.'
      && e8[0] === 'login' && e8[1] === 'انتهت مهلة تسجيل الدخول. سجّل الدخول مرة أخرى.';
    check('8 two-factor answers', ok8, JSON.stringify([a8, b8, c8, d8, e8]));
  } catch (e) {
    check('script', false, String(e).slice(0, 300));
  } finally {
    for (const c of open) await c.close().catch(() => {});
  }
  return results.join('\n');
}
