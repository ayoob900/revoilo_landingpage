# Revoilo-only sign-in pages — design

Date: 20 December 2026. App: `revoilo_landingpage`, site revoilo.com (its own Frappe site, with ERPNext).

## Why

On revoilo.com, Frappe's own pages show the ERPNext logo and favicon and Frappe's English layout:
`/login` (with "Login with Email Link"), `/login#signup` ("Signups have been disabled"), `/login#forgot`,
`/update-password` (the password-reset link) and the 404 page. The user wants these to be Revoilo only: nothing
that says or looks like Frappe or ERPNext.

Who uses them: `/login` is the sign-in for the Revoilo team (Administrators editing the site, staff opening
`/app` for Leads). Customers sign in at `/sign-in`, which sends them to their workspace on `saas.revoilo.com`;
that page is already Revoilo's and is not changed here.

## Approaches

1. **Own Revoilo pages (chosen by the user).** Replace the pages with ones in the landing page's design, Arabic
   and English, Revoilo logo and favicon, still calling Frappe's sign-in and password APIs. Set Revoilo's name,
   logo and favicon in the site settings so the admin area and any other Frappe page show Revoilo too.
2. Rebrand Frappe's pages: swap logo, favicon and name only. Quicker, but keeps Frappe's layout and English only.

## Goals

- `/login` — Revoilo page: email + password, "Forgot password?", show/hide password, errors in the page's
  language. No "Login with Email Link", no sign-up form, no social or LDAP buttons.
- Sign-up: `/login#signup` (and any sign-up link) goes to the home page's demo form (`/#demo`), the site's real
  way to start with Revoilo. (User's decision.)
- Forgot password on the same page: sends Frappe's reset email; always shows the same neutral "if this email has
  an account, a link is on its way" message (no account enumeration beyond what Frappe already does).
- `/update-password` — Revoilo page to set a new password from the reset link (`?key=`), and to change it when
  signed in (old + new password). Shows Frappe's strength feedback in plain words.
- 404 page — Revoilo design, both languages, link home.
- Two-factor sign-in keeps working: when Frappe asks for a code, the page shows a code step (with the QR code
  for first-time authenticator setup). Not visible today because 2FA is off, but must not lock anyone out.
- Site settings, set on install and on every migrate **only where empty or still pointing at Frappe/ERPNext
  assets**: Website Settings app name "Revoilo", app logo, favicon, splash image; System Settings app name
  "Revoilo"; Navbar Settings app logo. Result: browser tab icon, admin-area logo and loading splash are Revoilo.
- Emails: turn off the standard "Sent via ERPNext" footer (`disable_standard_email_footer`), so the reset email
  and all other site emails carry no ERPNext line.

## Non-goals

- `/sign-in` (customer sign-in) — unchanged.
- The admin area's own screens (`/app`) beyond logo, favicon, splash and name.
- Frappe's other web pages (`/me`, `/message`, `/logout`, print views): they get the Revoilo favicon and logo
  through the settings above, not a redesign.
- Translating Frappe's email texts.

## Anti-goals

- Anyone locked out: sign-in, two-factor, forgot/reset password and "redirect-to" after sign-in must behave as
  Frappe's do. A signed-in user opening `/login` is sent on, as Frappe does.
- An open redirect: `redirect-to` is checked with Frappe's own `sanitize_redirect`.
- Overwriting a logo or name the team set on purpose.

## Decisions (my calls, for the user to check)

- **Language.** `/login` and `/update-password` keep one URL (Frappe always sends people to `/login?redirect-to=…`):
  Arabic by default, an "English" link switches with `?lang=en` and keeps `redirect-to`. The 404 page is English
  when the missing path starts with `/en/`, Arabic otherwise.
- **Brand files.** The favicon, admin-area logo and loading splash use the square purple "R" icon
  (`revoilo-icon-256.png` and `favicon.ico`, copied into this app from the `revoilo` app's brand folder, since
  revoilo.com doesn't have that app). The pages themselves use the existing wordmark `logo.png`.
- **Which settings get replaced on migrate.** Only a value that is empty, the app name "Frappe" or "ERPNext", or a
  path under `/assets/frappe/` or `/assets/erpnext/`. Anything else was set on purpose and is left alone.
- **Two-factor.** The code step works for every method Frappe uses (authenticator app, SMS, email). For
  first-time authenticator setup Frappe emails a link to its `/qrcode` page; that page is not redesigned (it is
  only reached if 2FA is switched on) but gets the Revoilo favicon and logo from the settings.
- **Other sign-in answers Frappe gives** are handled as Frappe's page does: "password expired" (a reset email
  is sent and the page says so), "no app to open" (go home), too many attempts (429), wrong password (401).
- **Change password while signed in:** old + new + confirm, no "log out other sessions" box (System Settings'
  default applies); afterwards go where Frappe's response says.
- **Sign-up:** `#signup` never reaches the server, so a script on `/login` sends it to `/#demo`.
- **Pages:** `www/login.html` + `login.py`, `www/update-password.html` + `update_password.py`, `www/404.html` +
  `404.py`. Each `.py` keeps what Frappe's does: forward a signed-in user from `/login`, check `redirect-to` with
  Frappe's `sanitize_redirect`, set status 404, no caching. Frappe picks the page of the app listed last among the
  site's installed apps; only Frappe ships these routes and Frappe is always first, so this app's pages win.
- Social-login and LDAP buttons are dropped (none are set up on revoilo.com; if one is later, it needs adding).
- Look: the landing page's (wordmark, IBM Plex Sans Arabic / Inter, purple #7357EF), like `/sign-in`.
- Emails: the reset email's body stays Frappe's neutral text ("Reset your password…"); only the ERPNext footer
  line goes.

## Left to the builder

Exact wording in both languages, page layout details, the shape of the code step.

## Change after approval (user, 20 Dec 2026)

The sign-in page has **no forgot-password and no sign-up**: `/login` only signs people in (with the two-factor
code step if 2FA is on). `/update-password` stays, for reset links an administrator sends and for changing a
password while signed in; a bad or used link tells the person to ask an administrator for a new one. This
replaces the "Forgot password" goal and the "Sign-up → `/#demo`" decision above.

## Second change (user, 20 Dec 2026): sign-in only

No password page either: `/update-password` redirects (302) to `/login`, so Frappe's own page never shows.
Reset links Frappe emails therefore lead to the sign-in page; an administrator sets passwords in the admin area
(User → Set New Password). An expired password tells the person to ask an administrator. Revoilo pages left:
`/login` (with the two-factor code step) and the 404 page.
