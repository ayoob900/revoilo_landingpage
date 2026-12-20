# Website fixes, CRM leads and live editing — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix the client's 9 layout/content/data issues, turn demo requests into ERPNext Leads, let Administrator edit every text (and plan prices) directly on the six public pages, and add footer social icons.

**Architecture:** The six static `www` pages become thin Jinja wrappers over two shared templates (home, legal) plus a shared base (head, responsive header, footer). Every text is read through `c(key)` from a per-page/per-language content dict = JSON defaults (today's exact text) overlaid by a `Website Content` record. A browser-only editor script (loaded only for a signed-in System User, because Frappe's page cache is shared by all users) makes `data-k` elements editable and posts to one whitelisted save method that validates, stores, writes plan prices to `Revoilo Plan`, and clears the website cache.

**Tech Stack:** Frappe v16 www pages + Jinja, ERPNext v16 `Lead`, saas_revoilo `Revoilo Plan`, vanilla JS/CSS (no build step), Frappe `IntegrationTestCase`, Playwright MCP for layout checks.

**Spec:** `docs/superpowers/specs/2026-12-20-website-fixes-and-live-edit-design.md`

## Global Constraints

- Branch `version-16`; push target `origin version-16`. Local site: `admin.localhost` (control site; has `allow_tests`). Dev server port 8070.
- `hooks.py`: `required_apps = ["erpnext", "saas_revoilo"]`.
- Form values: plan options `undecided | starter | growth | enterprise`; team size `1-5 | 6-20 | 21+`.
- "Last updated" launch date: 2026-12-20, shown as `20 ديسمبر 2026` (ar) / `20 December 2026` (en).
- Phone breakpoint: `max-width: 767px` gets the one-row header + menu. Hero `h1`: `font-size: clamp(34px, 6vw + 12px, 52px)`.
- Honeypot class (both home pages): `position:absolute; width:1px; height:1px; padding:0; margin:-1px; overflow:hidden; clip:rect(0 0 0 0); clip-path:inset(50%); white-space:nowrap; border:0`. No negative `left/right` offsets anywhere.
- `html, body { overflow-x: hidden; } @supports (overflow: clip) { html, body { overflow-x: clip; } }` on every page (clip keeps `position: sticky` working).
- Sections reached by header links get `scroll-margin-top: 88px` (phone header ~64 px, desktop ~70 px).
- Editing is allowed only for users with role `System Manager`; in practice Administrator (other users are redirected away by `revoilo/access.py`, which we do not change).
- No HTML is stored; every content value is plain text and escaped on output. Plain text paste only in the editor.
- Card→plan mapping is fixed: `starter`, `growth`, `enterprise`. Never change a plan's `currency`; never write prices except from the editor.
- Do not install anything on production; do not touch `apps/revoilo` or `apps/saas_revoilo`.
- Run tests: `cd /Users/ahmad/Desktop/frappe-bench-v16 && bench --site admin.localhost run-tests --app revoilo_landingpage --module <module>`.

## Review Focus

1. Editor pastes formatted text (from Word/Docs) into a field → only plain text is inserted; saved value has no tags. (Task 6 checklist item 3.)
2. Price typed as `16,99`, `$16.99`, `١٦٫٩٩` or `abc` → first three save as `16.99`; `abc` is rejected with a readable message, nothing is saved. (Task 3 test.)
3. A later release adds a new default key, or removes one, while an old `Website Content` record exists → new key renders its default; removed key is ignored, never rendered, and dropped on next save. (Task 2 test.)
4. Guest has the page cached; editor saves → the next guest request shows the new text, not the cached one. (Task 4 test.)
5. Same visitor sends a second demo request with the same email → no error to the visitor; the existing Lead gets a note with the new request. (Task 1 test.)

---

### Task 1: ERPNext on the control site + demo request → Lead

**Files:**
- Modify: `revoilo_landingpage/hooks.py` (add `required_apps`, `after_install`, `after_migrate`)
- Create: `revoilo_landingpage/leads.py`
- Create: `revoilo_landingpage/install.py`
- Modify: `revoilo_landingpage/api.py`
- Create: `revoilo_landingpage/tests/__init__.py`, `revoilo_landingpage/tests/test_leads.py`

**Interfaces:**
- Produces: `leads.save_request(data: dict) -> str` (returns Lead name). `data` keys exactly as `api.request_demo` builds them: `full_name, company, email, phone, team_size, plan, lang`.
- Produces: `install.ensure_lead_source() -> None` (creates `UTM Source` named `Website` if missing).
- `api.TEAM_SIZES = {"1-5", "6-20", "21+"}`, `api.PLANS = {"undecided", "starter", "growth", "enterprise"}`.

- [ ] **Step 1: Install ERPNext on `admin.localhost`** — `bench --site admin.localhost install-app erpnext`, then complete ERPNext setup so `/app` loads for Administrator (company "Revoilo", country Saudi Arabia, currency SAR, language English). Done when `bench --site admin.localhost list-apps` shows erpnext and `frappe.is_setup_complete()` is true.

- [ ] **Step 2: Write failing tests** in `tests/test_leads.py` (`IntegrationTestCase`, rollback per test):
  - `test_request_creates_lead`: `save_request({"full_name":"سارة أحمد العتيبي","company":"شركة اختبار","email":"t1@example.com","phone":"+966500000000","team_size":"21+","plan":"starter","lang":"ar"})` → Lead exists with `first_name=="سارة"`, `last_name=="أحمد العتيبي"`, `company_name=="شركة اختبار"`, `email_id`, `mobile_no`, `status=="Lead"`, `request_type=="Product Enquiry"`, `utm_source=="Website"`, and one note whose text contains `21+`, `starter`, `ar`.
  - `test_repeat_email_adds_note`: two calls with the same email → one Lead, two notes, no exception.
  - `test_single_word_name`: `full_name="Ahmad"` → `first_name=="Ahmad"`, `last_name` empty.
  - `test_api_keeps_request_when_email_fails`: patch `frappe.sendmail` to raise → `api.request_demo(...)` returns `{"ok": True}`, Lead exists, no new `Error Log` row.
  - `test_api_new_values`: `team_size="21+"`, `plan="starter"` kept; old `"20+"`/`"basic"` become `""`/`"undecided"`.
  - `test_api_lead_failure_falls_back_to_error_log`: patch `leads.save_request` to raise → returns `{"ok": True}`, an `Error Log` row titled `Demo request not saved as Lead: <company>` exists, email still attempted.

- [ ] **Step 3: Run** `--module revoilo_landingpage.tests.test_leads` → FAIL (module `leads` missing).

- [ ] **Step 4: Implement.**
  - `leads.save_request`: split name at first space; if a Lead with `email_id` exists, append a row to its `notes` (`CRM Note`: `note`, `added_by="Administrator"`, `added_on=now`) and save; else insert a new Lead with the fields above and that first note. All with `ignore_permissions=True`. Note text: one line per field using `api.LABELS`.
  - `install.ensure_lead_source`; call it from `after_install` and `after_migrate` hooks.
  - `api.request_demo`: after validation and the hourly counter, call `leads.save_request` inside `try`; on exception roll back, `frappe.log_error(title=f"Demo request not saved as Lead: {company}"[:140], message=data JSON + traceback)`. Then send the email as today; on email failure roll back only the email (Lead already committed: call `frappe.db.commit()` right after the Lead is saved) and do **not** log. Over-50/hour branch: Lead saved, no email, no log. Replace `_keep_request` usages accordingly; delete it if unused.
  - Forms: in `www/ar.html` and `www/en/index.html` change option values `basic`→`starter`, `20+`→`21+` (labels unchanged). (These pages are rewritten in Task 5; the defaults there must keep the new values.)

- [ ] **Step 5: Run tests** → PASS.

- [ ] **Step 6: Commit** `feat: save demo requests as ERPNext Leads; align plan and team size values`.

---

### Task 2: Content storage (DocTypes, defaults, merge, validation)

**Files:**
- Create DocTypes (developer mode, module `Revoilo Landingpage`): `revoilo_landingpage/revoilo_landingpage/doctype/website_content/` and `.../revoilo_website_settings/`
- Create: `revoilo_landingpage/content/__init__.py`, `content/store.py`
- Create: `revoilo_landingpage/content/defaults/{home,privacy,terms}.{ar,en}.json` (6 files)
- Create: `revoilo_landingpage/tests/test_store.py`

**Interfaces:**
- DocType `Website Content`: `page` (Select `home\nprivacy\nterms`, reqd), `lang` (Select `ar\nen`, reqd), `content` (JSON), `last_updated` (Date). `autoname: format:{page}-{lang}`, `track_changes: 1`, permissions System Manager only.
- DocType `Revoilo Website Settings` (Single): `linkedin_url`, `x_url`, `instagram_url`, `tiktok_url` (Data, options `URL`). `track_changes: 1`, System Manager only.
- Produces in `content/store.py`:
  - `PAGES = ("home", "privacy", "terms")`, `LANGS = ("ar", "en")`
  - `defaults(page: str, lang: str) -> dict` (cached read of the JSON file)
  - `get_content(page: str, lang: str) -> dict` (defaults overlaid by the record; keys not in defaults ignored; a stored value whose shape no longer matches the default falls back to the default)
  - `clean(page: str, lang: str, values: dict) -> dict` (validates and normalises an editor payload; raises `frappe.ValidationError` with a readable message)
  - `save_content(page: str, lang: str, values: dict) -> dict` (calls `clean`, writes the record; for `privacy`/`terms` sets `last_updated=today`; returns the merged content)
  - `last_updated(page: str, lang: str) -> datetime.date` (record value, else `2026-12-20`)
  - `format_date(d: date, lang: str) -> str` (`20 ديسمبر 2026` / `20 December 2026`; Western digits in both)
  - `social_links() -> dict[str, str]` keys `linkedin, x, instagram, tiktok`, empty string when unset

**Content shapes** (only these three): `str`; `list[str]`; `list[dict[str, str]]` whose items have exactly the default item's keys. Defaults hold today's text verbatim from the current HTML (Arabic from `www/ar.html`, `www/privacy.html`, `www/terms.html`; English from `www/en/*`). Key naming `section.field`, e.g. `nav.product`, `hero.badge`, `hero.title`, `hero.accent` (the purple part of the h1), `hero.lead`, `how.steps` (list of `{n, title, text}` as the 6 steps show), `product.cards` (list of `{title, text}`; icons stay in the template by index, extra cards reuse the last icon), `product.extras` (list[str]), `shots.items` (`{title, text}`; images by index), `compare.before` / `compare.after` (list[str]), `pricing.title`, `pricing.note`, `pricing.per_user`, `pricing.contact_price` (the "Contact us"/"سعر حسب الاحتياج" text shown when a plan has no price), `plans.starter.name|desc|cta|features` (features list[str]), same for `growth` (+ `badge`) and `enterprise`, `faq.items` (`{q, a}`), `demo.*` (title, lead, every form label, every select option label, button, privacy note, success title/text, again button, `msg_busy`, `msg_fail`, `msg_many`), `footer.copyright`, `footer.privacy`, `footer.terms`, `meta.title`. Legal: `meta.title`, `hero.title`, `hero.lead`, `toc.title`, `sections` (list of `{title, body}`; `body` paragraphs separated by a blank line; numbering `1.` is added by the template, not stored). Shared header/footer labels live in each page's own file.

**Validation (`clean`):** unknown key → error; wrong shape → error; strings: strip, drop control chars except `\n` (and drop `\n` too for every field not named `body`/`a`/`text`/`lead`/`desc`), max 300 chars (2,000 for `a`, `text`, `lead`, `desc`; 10,000 for `body`); empty string → error "<key> can't be empty"; lists: 1–30 items. Missing keys in the payload keep their current value.

- [ ] **Step 1: Write failing tests** `test_store.py`:
  - `test_defaults_match_current_pages`: for each page/lang, `defaults()` loads and `hero.title` (home) equals `من أول عميل محتمل` (ar) / the English h1 first part; legal `sections` has 8 items (privacy) and 10 (terms).
  - `test_get_content_overlays_record`: save `{"hero.title": "X"}` for home/ar → `get_content` returns `X` and all other keys equal defaults.
  - `test_unknown_and_stale_keys`: record JSON containing `{"gone.key": "x", "faq.items": "not a list"}` (written directly) → `get_content` has no `gone.key` and `faq.items` equals the default.
  - `test_clean_rejects`: unknown key, empty `hero.title`, `faq.items=[]`, `faq.items=[{"q": "a"}]`, a 301-char `nav.product` → each raises `ValidationError`.
  - `test_clean_strips_newlines_in_single_line_fields`: `"hero.title": "a\nb"` → `"a b"`; `faq.items[0].a` keeps `\n`.
  - `test_legal_save_sets_last_updated`: `save_content("privacy","en",{...})` → `last_updated(...) == today`; untouched page → `date(2026,12,20)`.
  - `test_format_date`: `format_date(date(2026,12,20),"ar") == "20 ديسمبر 2026"`, en `"20 December 2026"`.
- [ ] **Step 2: Run** `--module revoilo_landingpage.tests.test_store` → FAIL.
- [ ] **Step 3: Create the DocTypes** (via `/app/doctype/new` in developer mode or JSON files), write the 6 defaults files, implement `store.py`. Cache `defaults()` with `functools.lru_cache`.
- [ ] **Step 4: Run** → PASS. Run `bench --site admin.localhost migrate` → no errors.
- [ ] **Step 5: Commit** `feat: Website Content storage with defaults and validation`.

---

### Task 3: Plan prices from `Revoilo Plan`

**Files:**
- Create: `revoilo_landingpage/content/pricing.py`
- Create: `revoilo_landingpage/tests/test_pricing.py`

**Interfaces:**
- `PLAN_KEYS = ("starter", "growth", "enterprise")`
- `get_prices() -> dict[str, dict]` → `{"starter": {"amount": "16.99" | None, "currency": "SAR"}, ...}`; `None` when the plan is missing, `has_monthly_price` is off, or price is 0.
- `parse_price(raw: str) -> Decimal | None` → `None` for empty/whitespace; accepts Arabic-Indic digits, `٫`/`,` as decimal separator, strips currency symbols/letters around the number; raises `frappe.ValidationError("Price must be a number, for example 16.99")` otherwise; rejects negatives and > 1,000,000.
- `set_price(plan_key: str, raw: str) -> None` → `None` result sets `has_monthly_price=0` (leaves `monthly_price` as is); a number sets `monthly_price` and `has_monthly_price=1`. Never touches `currency`. `ignore_permissions` is not used: caller must be System Manager.
- `format_price(amount: str, currency: str, lang: str) -> str` → `SAR 16.99` (en) / `16.99 ر.س` (ar, for SAR); other currencies: code + amount. Two decimals, Western digits.

- [ ] **Step 1: Write failing tests:** `parse_price` cases `"16,99"`, `"$16.99"`, `"١٦٫٩٩"` → `Decimal("16.99")`; `""` → `None`; `"abc"`, `"-1"` → `ValidationError`. `set_price("growth","24.99")` → plan has `monthly_price==24.99`, `has_monthly_price==1`, currency unchanged; `set_price("growth","")` → `has_monthly_price==0`; `get_prices()["growth"]["amount"] is None` after that. Unknown key `"basic"` → `ValidationError`. Restore plan values in `tearDown` (tests roll back, but assert currency unchanged explicitly).
- [ ] **Step 2: Run** `--module revoilo_landingpage.tests.test_pricing` → FAIL.
- [ ] **Step 3: Implement** `pricing.py`.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: read and write plan prices for the website`.

---

### Task 4: Editor API

**Files:**
- Create: `revoilo_landingpage/editor.py`
- Create: `revoilo_landingpage/tests/test_editor.py`

**Interfaces:**
- `@frappe.whitelist(methods=["GET"]) get_page(page: str, lang: str) -> dict` → `{"content": get_content(...), "prices": {key: amount_or_empty_string}, "social": social_links(), "csrf_token": frappe.sessions.get_csrf_token()}`; `frappe.only_for("System Manager")`.
- `@frappe.whitelist(methods=["POST"]) save_page(page: str, lang: str, content: str, prices: str | None = None, social: str | None = None) -> dict` (JSON strings) → `frappe.only_for("System Manager")`; validates everything first (content via `store.clean`, every price via `pricing.parse_price`, social URLs must be empty or `https://` with host ending in `linkedin.com`, `x.com`/`twitter.com`, `instagram.com`, `tiktok.com` respectively), then writes all of it, then `frappe.website.utils.clear_cache()`. `prices` only allowed when `page == "home"`. Returns `{"ok": True, "last_updated": "<formatted>" | None}`. Any validation error → nothing written.

- [ ] **Step 1: Write failing tests:** Guest and a plain Website User calling either method → `frappe.PermissionError`; Administrator `save_page("home","ar", json.dumps({"hero.title":"جديد"}), json.dumps({"starter":"16.99"}), json.dumps({"linkedin":"https://www.linkedin.com/company/revoilo"}))` → content, price and settings saved; bad social host (`https://evil.com`) → `ValidationError` and the content change from the same call is **not** saved; `prices` on `privacy` → `ValidationError`; cache: set `frappe.cache.set_value("website_page::ar", {"en": "old"})`, call `save_page` → key gone.
- [ ] **Step 2: Run** `--module revoilo_landingpage.tests.test_editor` → FAIL.
- [ ] **Step 3: Implement** `editor.py`.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: editor API to load and save page content`.

---

### Task 5: Templates, layout fixes and social icons

**Files:**
- Create: `revoilo_landingpage/templates/landing/base.html` (doctype, `<html lang dir>`, head with fonts and the global CSS below, header, footer, honeypot class, editor loader), `templates/landing/home.html`, `templates/landing/legal.html`, `templates/landing/icons.html` (Jinja macros: 4 social SVGs + product card icons)
- Create: `revoilo_landingpage/content/render.py`
- Replace contents of: `www/ar.html`, `www/en/index.html`, `www/privacy.html`, `www/terms.html`, `www/en/privacy.html`, `www/en/terms.html` (each becomes `{% extends "templates/landing/home.html" %}` or `legal.html`)
- Create: `www/ar.py`, `www/en/index.py`, `www/privacy.py`, `www/terms.py`, `www/en/privacy.py`, `www/en/terms.py`
- Create: `revoilo_landingpage/tests/test_render.py`

**Interfaces:**
- `render.page_context(context, page: str, lang: str) -> None` sets on `context`: `c` (callable `c(key) -> value`), `lang`, `dir` (`rtl`/`ltr`), `page`, `prices` (from `pricing.get_prices()` formatted with `format_price`, else `None`), `social` (`store.social_links()`), `last_updated` (formatted, legal only), `alt_url` (other language URL), `no_breadcrumbs=1`, `no_header=1`, `full_width=1`. Each `www/*.py` `get_context` is one call to it.
- DOM contract the editor (Task 6) relies on — every editable element carries one of:
  - `data-k="<key>"` on the element whose text is the value (string keys).
  - `data-list="<key>"` on the container of a list; each item has `data-item`; inside, `data-f="<field>"` per dict field (list[str] items are the `data-item` element itself).
  - `data-price="<plan_key>"` on the price amount element (rendered even when no price; then it contains the `pricing.contact_price` text and has `data-empty`).
  - `data-social="<linkedin|x|instagram|tiktok>"` on each footer link; `hidden` when its URL is empty.
  - `<body data-page="home|privacy|terms" data-lang="ar|en">`.
  - Form `<option>` labels and form JS messages: messages go in `<script type="application/json" id="lp-msg">` built from `demo.msg_*`; option labels and placeholders are `data-k` elements (the editor edits option text via an "edit form text" list in its panel, since options can't be clicked).

**Layout requirements (Global Constraints values apply):**
- Header ≥768 px: as today. <768 px: one row — logo, "Request a demo" button, menu button (`aria-expanded`, `aria-controls`, label from `nav.menu` key). The menu is a panel under the header with section links (home only), language switch and "Log in" (home) / "Home" (legal). Closes on link tap, Escape, and outside click. No JS → links remain reachable (panel shown via `:target` or the button degrades to an anchor; implementer's choice).
- Legal pages use the same header partial (no section links).
- `scroll-margin-top: 88px` on `#product, #how, #pricing, #faq, #demo` and legal `section[id]`.
- Side padding 20 px under 480 px, 24 px above. Form fields `width: 100%; box-sizing: border-box`. Pricing grid `minmax(min(100%, 280px), 1fr)`.
- Footer: 4 icon links (24 px, `aria-label` "LinkedIn", "X", "Instagram", "TikTok", `target="_blank" rel="noopener noreferrer"`), in visual order LinkedIn, X, Instagram, TikTok.
- Pricing card amount: `prices[plan]` when set, else `c("pricing.contact_price")`; `per_user` note shown only when a price is set.
- Legal: TOC built from `sections` titles with numbering `1.`…; "Last updated" line = `c("updated_label")`: `last_updated`.
- Editor loader at end of `<body>` (inline, tiny): if `document.cookie` has `system_user=yes` and `user_id` not `Guest`, append `<link>` to `/assets/revoilo_landingpage/css/editor.css` and `<script>` to `/assets/revoilo_landingpage/js/editor.js`. Nothing else editor-related is rendered by the server.

- [ ] **Step 1: Write failing tests** `test_render.py` (render via `frappe.website.serve.get_response_content(path)` as Guest, or `frappe.get_test_client`/`render_template` equivalent available in v16):
  - `test_pages_render_default_text`: `/`, `/en`, `/privacy`, `/en/privacy`, `/terms`, `/en/terms` return 200 and contain their `hero.title` default.
  - `test_no_offscreen_honeypot`: no page contains `-10000px` or `left: -`; both home pages contain `name="website"` inside an element with the honeypot class.
  - `test_overflow_and_scroll_margin`: CSS contains `overflow-x: clip` and `scroll-margin-top: 88px`.
  - `test_form_values`: home pages contain `value="starter"` and `value="21+"`, not `value="basic"` / `value="20+"`.
  - `test_last_updated`: legal pages contain `20 ديسمبر 2026` / `20 December 2026`; none contains `[date]` or `[التاريخ]`.
  - `test_social_icons`: with settings empty → no visible `data-social` link (all `hidden`); set `linkedin_url` → `/` contains `href="https://www.linkedin.com/company/revoilo"` without `hidden`.
  - `test_prices`: no plan price → three cards show `pricing.contact_price`; set starter 16.99 → `/en` shows `SAR 16.99`.
  - `test_edited_text_is_escaped`: save `hero.title = "<script>x</script>"` → page contains `&lt;script&gt;` and not `<script>x`.
- [ ] **Step 2: Run** `--module revoilo_landingpage.tests.test_render` → FAIL.
- [ ] **Step 3: Build the templates**, copying today's markup and inline styles section by section and swapping literal text for `c(...)`. Move repeated inline styles to classes in the base `<style>` where it removes duplication; visual output must stay the same at ≥768 px.
- [ ] **Step 4: Run** → PASS. Also run all earlier test modules → PASS.
- [ ] **Step 5: Visual check** with Playwright: before starting Step 3, take 1366 px and 375 px full-page screenshots of all 6 pages into the scratchpad; after Step 4, take them again and compare. Expected: no visible change at 1366 px except the footer icons (hidden while URLs are empty, so none); at 375 px only the header, h1 size and spacing change.
- [ ] **Step 6: Commit** `feat: render pages from editable content; fix overflow, mobile header, social links`.

---

### Task 6: In-page editor (browser)

**Files:**
- Create: `revoilo_landingpage/public/js/editor.js`, `revoilo_landingpage/public/css/editor.css`
- Create: `revoilo_landingpage/tests/editor_checklist.md` (manual/Playwright steps below, kept for re-runs)

**Interfaces:**
- Consumes: Task 4 `get_page` (GET, returns `csrf_token`) and `save_page` (POST, header `X-Frappe-CSRF-Token: <csrf_token>`); Task 5 DOM contract. The token can't be in the HTML because the page cache is shared with guests.

**Behaviour:**
- Fixed bar (bottom of viewport, `z-index` above header, RTL-aware): "Edit page" → edit mode; in edit mode: "Save", "Cancel", "Links", "Form text". Bar text in the page language.
- Edit mode: all `[data-k]`, `[data-f]`, `[data-list] > [data-item]` (string items), `[data-price]` get `contenteditable="plaintext-only"` (fallback `true` + paste handler inserting `text/plain` only); dashed outline on hover/focus; links inside editable elements don't navigate. Enter in single-line fields does nothing; `<details>` FAQ items open in edit mode.
- Lists: each item gets a small "×" (remove; disabled when 1 item left); each list gets "+ add" that clones the last item with its text selected.
- Prices: editing the amount element; empty means "no price".
- "Links" panel: 4 URL inputs prefilled from `get_page().social`.
- "Form text" panel: inputs for the form's option labels, placeholders and `demo.msg_*`.
- Save: serialise only keys present in the DOM/panels (`innerText`, trimmed; dict items from `data-f`) → `save_page`; on success reload the page; on error show the server message in the bar and keep edits. `beforeunload` warning while there are unsaved edits. Cancel reloads.

- [ ] **Step 1: Write the checklist** (`tests/editor_checklist.md`) with these checks, each pass/fail:
  1. As Guest: no bar, no request to `editor.js` (Playwright network log).
  2. As Administrator on `/`: bar visible; edit hero title, save → reload shows new text; as Guest (new context) the new text shows.
  3. Paste `<b>bold</b> text` from clipboard HTML → saved value is `bold text`.
  4. Add an FAQ item, remove another, save → counts match after reload.
  5. Set starter price `16,99` → card shows `16.99 ر.س` (ar) and `SAR 16.99` on `/en`; clear it → "contact" text returns.
  6. Bad LinkedIn URL → error shown, nothing saved (reload shows old values).
  7. Edit a Privacy section body (two paragraphs) → saved, "Last updated" shows today.
  8. Phone width 375 px: bar usable, doesn't cover the Save button of the page form.
- [ ] **Step 2: Run the checklist** with Playwright → all FAIL (no editor yet).
- [ ] **Step 3: Implement** `editor.js` / `editor.css` (no dependencies, no build). `bench build --app revoilo_landingpage` not needed for plain `public/` files; verify `/assets/revoilo_landingpage/js/editor.js` serves.
- [ ] **Step 4: Run the checklist** → all PASS. Restore any content you changed (or delete the `Website Content` records) afterwards.
- [ ] **Step 5: Commit** `feat: in-page editor for administrators`.

---

### Task 7: Client acceptance pass and deliverables

**Files:**
- Create: `docs/client/2026-12-20/` screenshots (`ar-top.png`, `ar-pricing.png`, `ar-demo.png`, `en-*.png` at 375 px) and `test-requests.md`
- Modify (only if a check fails): templates from Task 5

- [ ] **Step 1: Width check** with Playwright at 375×812 and 1366×768 on all 6 pages: `document.documentElement.scrollWidth === innerWidth` and `window.scrollTo(500,0)` leaves `scrollX === 0`. Expected: true everywhere.
- [ ] **Step 2: Header check** at 375 px: header height ≤ 72 px, one row; menu opens/closes; tapping "Pricing" leaves the pricing `h2` fully below the header (`h2.getBoundingClientRect().top >= header.offsetHeight`).
- [ ] **Step 3: Headline check**: computed h1 font size 34 px at 375 px, 52 px at 1366 px; h1 is 2–3 lines at 375 px (height / line-height).
- [ ] **Step 4: 360/390/430 px pass** on `/` and `/en`: no element with `scrollWidth > clientWidth` among text and buttons (excluding scroll containers), form inputs' width equals their label's width.
- [ ] **Step 5: Screenshots** at 375 px: AR and EN top, pricing, demo form → `docs/client/2026-12-20/`.
- [ ] **Step 6: Three test requests** through the real form (Playwright, 3 different emails, wait >3 s before submit; the per-IP limit is 5/hour) → 3 Leads in `/app/lead` with source Website. Record Lead names, emails and the email outcome in `test-requests.md`, with a screenshot of the Lead list. Delete the 3 test Leads afterwards only if the user asks.
- [ ] **Step 7: Full test run** `bench --site admin.localhost run-tests --app revoilo_landingpage` → all PASS.
- [ ] **Step 8: Commit** `docs: client acceptance screenshots and test request results`.
