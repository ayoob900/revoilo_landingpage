# Revoilo-only sign-in pages Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace Frappe's `/login`, `/update-password` and 404 pages on revoilo.com with Revoilo pages, and set Revoilo's name, logo, favicon and splash in the site settings, with no "Sent via ERPNext" email footer.

**Architecture:** This app ships `www/login`, `www/update-password` and `www/404` (html + py). Frappe resolves a route to the last app in the site's installed-apps list that has the file, and only Frappe ships these, so ours win. The pages are plain HTML + small vanilla JS in the landing page's look, calling Frappe's own endpoints (`/api/method/login`, `user.reset_password`, `user.update_password`). `install.py` sets brand settings on install/migrate, only over empty or Frappe/ERPNext values.

**Tech Stack:** Frappe v16 www pages (Jinja + `get_context`), vanilla JS, Frappe `IntegrationTestCase`, Playwright for browser checks.

**Spec:** `docs/superpowers/specs/2026-12-20-revoilo-auth-pages-design.md`

## Global Constraints

- No visible "Frappe" or "ERPNext" text, logo or favicon on `/login`, `/login#forgot`, `/update-password`, 404.
- Arabic by default; `?lang=en` switches `/login` and `/update-password` and keeps `redirect-to`; 404 is English for paths starting `/en/`.
- `#signup` → `/#demo` (script redirect).
- Signed-in user opening `/login` is forwarded exactly as Frappe's `login.py` does; `redirect-to` passes through Frappe's `sanitize_redirect` (server) and is same-origin-checked again in JS.
- Handle Frappe's login answers: "Logged In", "Password Reset", "No App", `verification` (2FA code step with `tmp_id` + `otp`), 401, 417, 429, 500.
- Brand settings replaced only if empty, "Frappe"/"ERPNext", or under `/assets/frappe/` / `/assets/erpnext/`.
- All page text escaped; no new endpoints.
- `no_cache = 1` on all three pages; 404 sets `http_status_code = 404`.

## Review Focus

1. `redirect-to` with another host (`https://evil.com/x`) or `//evil.com` → never followed after sign-in.
2. A user with two-factor on → code step appears; a right code signs in; a wrong one shows an error, no lock-out.
3. Reset link already used or expired → clear message, link to "Forgot password?", no crash.
4. Team-set logo/name (e.g. a custom favicon) survives `bench migrate`.
5. Signed-in user opening `/update-password` without a key → change-password form (old + new), not the reset form.

---

### Task 1: Brand settings, brand files, email footer

**Files:**
- Create: `revoilo_landingpage/public/images/icon-256.png`, `revoilo_landingpage/public/images/favicon.ico` (copied from `apps/revoilo/revoilo/public/brand/revoilo-icon-256.png` and `favicon.ico`)
- Modify: `revoilo_landingpage/install.py`
- Test: `revoilo_landingpage/tests/test_brand.py`

**Interfaces:**
- Produces: `install.ensure_brand() -> None` (called by `after_install` and `after_migrate`); constants `BRAND_NAME = "Revoilo"`, `ICON = "/assets/revoilo_landingpage/images/icon-256.png"`, `FAVICON = "/assets/revoilo_landingpage/images/favicon.ico"`.

- [ ] **Step 1: Write the failing tests** in `test_brand.py`:
  - `test_sets_brand_over_frappe_defaults`: Website Settings `app_name="ERPNext"`, `app_logo="/assets/erpnext/images/erpnext-logo.svg"`, `favicon=""`, `splash_image=""`; System Settings `app_name="Frappe"`; Navbar Settings `app_logo=""`; System default `disable_standard_email_footer=0` → after `ensure_brand()`: Website `app_name=="Revoilo"`, `app_logo==ICON`, `favicon==FAVICON`, `splash_image==ICON`; System `app_name=="Revoilo"`; Navbar `app_logo==ICON`; `frappe.db.get_default("disable_standard_email_footer")` is truthy.
  - `test_keeps_team_choices`: Website `favicon="/files/our.ico"`, `app_name="Revoilo KSA"` → unchanged after `ensure_brand()`.
  - `test_brand_files_exist`: both files exist under `public/images`.
  - Each test restores the settings it changed.
- [ ] **Step 2:** Run `bench --site admin.localhost run-tests --app revoilo_landingpage --module revoilo_landingpage.tests.test_brand` → FAIL (no `ensure_brand`).
- [ ] **Step 3:** Copy the two files; implement `ensure_brand()`; call it from `after_install` and `after_migrate`. A value is replaceable when `not value`, `value in ("Frappe", "ERPNext")`, or it starts with `/assets/frappe/` or `/assets/erpnext/`. Email footer: `frappe.db.set_default("disable_standard_email_footer", 1)`.
- [ ] **Step 4:** Same command → PASS; full suite green.
- [ ] **Step 5:** Commit `feat: Revoilo name, logo, favicon and splash; no ERPNext email footer`.

### Task 2: `/login` page

**Files:**
- Create: `revoilo_landingpage/www/login.py`, `revoilo_landingpage/www/login.html`, `revoilo_landingpage/content/auth_text.py` (AR/EN strings for login, update-password, 404)
- Test: `revoilo_landingpage/tests/test_auth_pages.py`

**Interfaces:**
- Consumes: Task 1 `ICON`/`FAVICON` paths.
- Produces: `auth_text.TEXT[lang][key]`; `auth_text.lang_from(request_args) -> "ar"|"en"`; page context keys `t`, `lang`, `dir`, `other_lang_url`, `redirect_to`, `logo`.

- [ ] **Step 1: Failing tests** (render as Guest via `frappe.website.serve.get_response`, like `test_render._html`):
  - `test_login_is_revoilo_only`: `/login` 200; HTML contains `lang="ar"`, `dir="rtl"`, the wordmark `/assets/revoilo_landingpage/images/logo.png`, `FAVICON`; contains none of (case-insensitive) `frappe`-branding strings: `erpnext`, `Login with Email Link`, `frappe-favicon`, `erpnext-logo`, `Powered by`; contains `href="/#demo"`-handling script for `#signup`.
  - `test_login_english`: `/login?lang=en&redirect-to=/app/lead` → `lang="en"`, `dir="ltr"`; the Arabic switch link keeps `redirect-to=%2Fapp%2Flead`.
  - `test_redirect_to_is_sanitized`: `/login?redirect-to=https://evil.com/x` → page's embedded redirect value has no `evil.com`.
  - `test_signed_in_user_is_forwarded`: as Administrator, `/login` → 3xx to `/desk` (or Frappe's default path), as Frappe does.
  - (Check the raw HTML for "frappe" only in branding strings: Frappe's JS isn't loaded at all, so no `/assets/frappe/` path should appear — assert that too.)
- [ ] **Step 2:** Run module → FAIL.
- [ ] **Step 3:** Implement. `login.py`: `no_cache = 1`; copy the signed-in forward from Frappe's `login.py` (lines 25–37); `redirect_to = sanitize_redirect(args.get("redirect-to"))`; `context.no_header = True`. `login.html`: standalone document (no `{% extends %}`), the `/sign-in` look; three views in one page — sign in, forgot password, two-factor code — switched by JS (`#forgot` shows forgot; `#signup` → `location.replace('/#demo')`). JS posts `application/x-www-form-urlencoded` with `fetch`, `Accept: application/json`, `credentials: 'same-origin'`:
  - sign in → `/api/method/login` (`usr`, `pwd`); answers handled per Global Constraints; on "Logged In" go to the sanitized `redirect-to` (same-origin check in JS: must start with `/` and not `//`) else `home_page`.
  - code step → `/api/method/login` (`otp`, `tmp_id`), `tmp_id` kept in a JS variable (and cookie, as Frappe does).
  - forgot → `/api/method/frappe.core.doctype.user.user.reset_password` (`user`), always show the neutral message in the page's language.
  - All messages from `TEXT`; server text is never inserted as HTML (`textContent`).
- [ ] **Step 4:** Module PASS; full suite green.
- [ ] **Step 5:** Commit `feat: Revoilo sign-in page replacing Frappe's /login`.

### Task 3: `/update-password` and 404

**Files:**
- Create: `revoilo_landingpage/www/update-password.html`, `revoilo_landingpage/www/update_password.py`, `revoilo_landingpage/www/404.html`, `revoilo_landingpage/www/404.py`
- Modify: `revoilo_landingpage/content/auth_text.py`, `revoilo_landingpage/tests/test_auth_pages.py`

**Interfaces:**
- Consumes: Task 2 `auth_text`, page look.

- [ ] **Step 1: Failing tests:**
  - `test_update_password_page`: `/update-password?key=abc` as Guest → 200, Revoilo-only (same forbidden list), has new + confirm fields, no old-password field.
  - `test_update_password_signed_in`: as Administrator, `/update-password` → has old-password field.
  - `test_404_is_revoilo`: `/no-such-page-xyz` → 404, Arabic, Revoilo-only; `/en/no-such-page` → 404, English.
- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3:** Implement. `update_password.py`: `no_cache = 1`, `key` from args, `signed_in = frappe.session.user != "Guest"`. JS posts to `frappe.core.doctype.user.user.update_password` (`new_password`, `key` or `old_password`, `logout_all_sessions=0`); 200 with `message` → success text, then go to `message` after 2 s; 401 → "old password incorrect"; 410/417/other → show the server's message text (it is Frappe's `_()` text, shown with `textContent`) plus a link to `/login#forgot`. Live hint: at least 8 characters and a number or symbol (Frappe's rule). `404.py`: `context.http_status_code = 404`, `no_cache = 1`, language from `frappe.local.request.path`.
- [ ] **Step 4:** PASS; full suite green.
- [ ] **Step 5:** Commit `feat: Revoilo password and 404 pages`.

### Task 4: Browser checks and acceptance

**Files:**
- Create: `revoilo_landingpage/tests/e2e/auth_check.js`, `revoilo_landingpage/tests/e2e/auth_checklist.md`
- Create: `docs/client/2026-12-20/auth-*.png` (screenshots)

- [ ] **Step 1:** Write `auth_check.js` (Playwright `browser_run_code`), using a throw-away user `lp-auth-test@example.com` with a known password created and deleted via console (documented in the checklist). Checks:
  1. `/login` AR and `?lang=en` EN: no "frappe"/"erpnext" in visible text, favicon is `FAVICON`.
  2. Wrong password → error in page language; right password → lands on `/app` (or `redirect-to=/app/lead` → `/app/lead`).
  3. `redirect-to=https://evil.com/x` → after sign-in, still on our host.
  4. `#forgot` → neutral message shown.
  5. `#signup` → ends on `/#demo`.
  6. Reset link (key generated via console `user._reset_password()` captured from `reset_password_key` flow — or `frappe.utils.password` helper; see checklist) → set new password → can sign in with it; reuse of the link → error + link to forgot.
  7. Signed-in change password at `/update-password` works.
  8. 404 AR and EN show Revoilo.
  9. Phone width 375: no sideways scroll on all three pages.
- [ ] **Step 2:** Run it; all PASS. Take screenshots (AR/EN login at 375 and 1366, update-password, 404) into `docs/client/2026-12-20/`.
- [ ] **Step 3:** Clean up the test user; run full suite.
- [ ] **Step 4:** Commit `test: browser checks for Revoilo sign-in pages`.
