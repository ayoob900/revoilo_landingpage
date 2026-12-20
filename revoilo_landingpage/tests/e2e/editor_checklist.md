# In-page editor checklist

Run against a local site (default `http://admin.localhost:8070`) with Playwright.

1. Get an Administrator session id without changing any password:
   `printf 'import frappe\nfrappe.utils.set_request(path="/")\nfrom frappe.auth import CookieManager, LoginManager\nfrappe.local.cookie_manager = CookieManager(); frappe.local.login_manager = LoginManager()\nfrappe.local.login_manager.login_as("Administrator")\nfrappe.db.commit(); print("SID", frappe.session.sid)\n' | bench --site admin.localhost console`
2. Run `editor_check.js` with Playwright's `browser_run_code` (file option); first line sets `SID`.
3. Before and after the run, reset content: `bench --site admin.localhost execute revoilo_landingpage.tests.e2e.reset.run`
   (deletes `Website Content` records, clears social links and the page cache).
4. Every check prints PASS/FAIL.

Checks:
1. As Guest: no edit bar, and no request for `editor.js`.
2. As Administrator on `/`: bar visible; edit the hero title, save → after reload the new text shows; a Guest context sees it too.
3. Paste HTML (`<b>bold</b> text`) → saved value is `bold text`.
4. Add an FAQ item, remove another, save → counts match after reload.
5. Change the starter price on `/` to `$19.99` → shown on `/`, unchanged on `/en`; deleting the whole price → error shown, nothing saved.
6. Bad LinkedIn URL → error shown, nothing saved.
7. Edit a Privacy section body (two paragraphs) → saved, "Last updated" shows today.
8. Phone width 375 px: the bar fits on screen and doesn't cover the demo form's submit button when scrolled to it.
9. Deleting the whole price shows "هذا الحقل لا يمكن أن يكون فارغًا" (no internal key name) and outlines the price in red.
10. Enter adds nothing in one-line fields such as the hero lead; FAQ answers still take line breaks.
11. "Other text" lists the 2 screenshots' image descriptions; changing the first one saves to its `alt`.
