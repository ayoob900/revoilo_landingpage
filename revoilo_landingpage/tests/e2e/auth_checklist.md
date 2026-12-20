# Sign-in pages checklist

The Revoilo pages that replace Frappe's: `/login` (sign-in only, with the two-factor code step) and the
404 page. `/update-password` redirects to `/login`.

1. Create the throw-away user:
   `printf 'from revoilo_landingpage.tests.e2e import auth_setup\nauth_setup.setup()\n' | bench --site admin.localhost console`
   (prints EMAIL and PASSWORD).
2. Put them into `auth_check.js` (`__EMAIL__`, `__PASSWORD__`) and run it with Playwright's `browser_run_code`.
3. Delete the user: `printf 'from revoilo_landingpage.tests.e2e import auth_setup\nauth_setup.teardown()\n' | bench --site admin.localhost console`

Checks:
1. `/login` in Arabic and English: no "Frappe"/"ERPNext" text, Revoilo favicon.
2. Wrong password → Arabic error, still on `/login`.
3. Right password with `redirect-to=/app/lead` → goes to `/app/lead`, signed in.
3b. No `redirect-to` → the page Frappe's sign-in answer names (`redirect_to`, else `home_page`).
4. `redirect-to` pointing at another site → never followed.
5. `#forgot`, `#signup` and `/update-password` all end on the sign-in form; no forgot or sign-up links.
6. 404 page: Arabic, and English for `/en/...` addresses, status 404.
7. Phone width 375 px: nothing wider than the screen.
8. Two-factor answers (faked with Playwright routes, since 2FA is off): app code → code step with Arabic text;
   code not sent / authenticator not set up → stays on sign-in with a message; emailed code → code step; session
   expired on the code step → back to sign-in with "sign in again".
