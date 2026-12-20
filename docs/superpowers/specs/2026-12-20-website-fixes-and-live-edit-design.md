# Revoilo website: client fixes, CRM leads, live editing, social links

Date: 2026-12-20
App: `revoilo_landingpage` (revoilo.com). Runs on the SaaS **control** site (locally `admin.localhost`, which has frappe, revoilo, saas_revoilo, revoilo_landingpage).
Source: client PDF "Revoilo website: required changes" (20 Dec 2026) plus follow-up requests in chat.

## Intent

The client reviewed the site on a phone and a laptop and found layout bugs, placeholder content and a fragile demo-request pipeline. On top of fixing those, the Revoilo team wants to run the website themselves: change any text or price, and update Privacy/Terms, straight on the page the way WordPress lets you, without a developer. Demo requests should land in a CRM as Leads, and the footer should link to their social accounts.

Success: the client's acceptance checks pass (no sideways scroll at 375 px and 1366 px, one-row phone header, etc.), the team can log in and edit the live page, and every demo request becomes an ERPNext Lead.

## Goals

### A. Client PDF fixes (all pages: Home, Privacy, Terms, Arabic and English)
1. Honeypot "Website" field: stop pushing it `left:-10000px`; hide it as a 1 px clipped box (`position:absolute; width:1px; height:1px; overflow:hidden; clip:rect(0 0 0 0); clip-path:inset(50%); white-space:nowrap`) on both home pages. This is what widens the RTL page to ~10,000 px.
2. `html, body { overflow-x: clip }` (fallback `hidden`) on every page.
3. Under 768 px the sticky header is one row: logo + "Request a demo" + a menu button. Section links, language switch and "Log in" move into a menu that the button opens (accessible: `aria-expanded`, closes on link tap and Escape).
4. `scroll-margin-top` on the home sections (`product`, `how`, `pricing`, `faq`, `demo`) so anchor jumps don't hide titles under the header.
5. Hero `h1` uses `clamp()`: about 34 px on phones, 52 px on desktop.
6. Responsive pass at 360, 390, 430 px: nothing cut off, consistent side padding, form fields full width.
7. "Last updated" on Privacy and Terms shows a real date: 20 December 2026 at launch, and after that the date of the last save of that page's content (see C).
8. Form values match the client's API contract: plan `starter` (was `basic`), team size `21+` (was `20+`). Update both forms **and** the allowed sets in `api.py`. The PDF's text layer says "21" while the rendered page shows "21+"; we use `21+`.
9. Demo requests no longer depend on the Error Log (see B).

The deliverables the client asked for (phone screenshots of AR and EN top, pricing and demo form, plus proof of 3 test requests) are produced with Playwright against the local site.

### B. Demo request → ERPNext Lead
- Install ERPNext on the control site (user's decision). Locally on `admin.localhost`; production install is done by the team after a backup (not by us).
- `request_demo` creates an ERPNext `Lead` first (with `ignore_permissions`), then tries the email. If email fails, the Lead is already stored; nothing goes to the Error Log for normal requests. Error Log is used only if creating the Lead itself fails (a real fault).
- Field mapping: `first_name`/`last_name` from full name (split at first space; `lead_name` is set by ERPNext), `company_name`, `email_id`, `mobile_no`, `status = "Lead"`, `request_type = "Product Enquiry"`, source = Website if a "Website" Lead Source exists (create it on install if missing), team size and plan and page language stored in a CRM note or the `notes`/description area so sales sees them.
- Keep existing protections: honeypot, minimum fill time, 5/hour per IP, 50 emails/hour, 500 saves/hour.
- Duplicate email: still create a new Lead? **Builder's call, see below.**
- App declares `required_apps = ["erpnext", "saas_revoilo"]` in hooks (user: ERPNext is a requirement; saas_revoilo because prices come from Revoilo Plan, see C). No special "ERPNext missing" branch: if Lead creation fails for any reason, the request is emailed and kept in the Error Log as a real fault, so nothing is lost.

### C. Live editing (WordPress-like), Arabic and English
- **Who**: Administrator only, for now (user decision). The revoilo app (`revoilo/access.py`) redirects every other signed-in user away from `/` and `/app`, and we do not change that app. Sales also opens Leads as Administrator. The save method still checks the System Manager role, so a future editor role needs only the access change. Visitors never see editing UI. Editors sign in on the standard `/login` page.
- **How it looks**: a logged-in editor visiting `/`, `/en`, `/privacy`, `/en/privacy`, `/terms`, `/en/terms` sees a small fixed bar: "Edit page" → page enters edit mode. Every editable text gets a dashed outline on hover; clicking makes it editable in place (`contenteditable`, plain text). Prices are editable text. Repeating items (FAQ entries, plan feature lines) get small "+ add" / "× remove" controls. A "Links" button opens a small panel for the social URLs. "Save" and "Cancel" in the bar; unsaved-changes warning on leave.
- **Storage**: one DocType **"Website Content"** (module in this app), one record per page per language (e.g. `home-ar`, `home-en`, `privacy-ar` …), holding a JSON map `key → value` (lists for repeating items). Track Changes on, so Frappe's version history shows who changed what. Plus a Single DocType **"Website Settings Revoilo"** (name is the builder's call) for language-independent things: social URLs (LinkedIn, X, Instagram, TikTok) and the demo request recipients if useful.
- **Rendering**: the current static `.html` files become Jinja templates with a Python controller per page. Every text is written as `{{ c("hero.title", "<current text as default>") }}`, so an empty database renders the site exactly as it is today. Editable elements carry `data-k="hero.title"` only in edit mode, or always (builder's call); values are escaped on output.
- **Prices live in `Revoilo Plan`** (saas_revoilo, the plans billing uses; user decision), and are set by the website editor: each card's price is edited on the page and saved to that plan's `monthly_price` (`has_monthly_price` on; clearing it turns `has_monthly_price` off). Cards map to plans by fixed key: `starter`, `growth`, `enterprise`. The price shows in the plan's own currency (SAR today). A plan without a monthly price (`has_monthly_price` off, or price 0) shows the editable "Contact us" text instead. We do not change any plan's currency, and we write no prices ourselves (user decision): all three plans have no price today, so at launch every card shows "Contact us" until the editor enters prices.
- **Everything else on the cards is website text** (user decision): plan names, descriptions, feature lines, badges, buttons and the "per user per month" note are Website Content, not the plan's labels or features table. So the website's wording never changes the names or features customers see inside the platform.
- **Text only, no HTML**, except legal pages: each legal section has a title (plain text) and a body where paragraphs are separate items (plain text each). No raw HTML is stored, so no XSS surface. Links inside legal text (the contact email) stay in the template.
- **Saving**: a whitelisted method, allowed only for the editor roles, that validates keys belong to that page, trims and length-limits values, saves the record, sets "Last updated" for legal pages to today, and clears the website cache so guests see the change immediately (guest pages stay cached).
- Sign-in pages are out of scope for editing.

### D. Footer social icons
- LinkedIn, X, Instagram, TikTok icons (inline SVG, no external icon library) in the footer of all six pages, opening in a new tab with `rel="noopener"`.
- URLs come from settings (C). An icon is hidden while its URL is empty, so we can ship before the team has the URLs.

## Non-goals
- Changing the design, colours or layout beyond the PDF's fixes.
- Editing images, the logo, or section order; adding new sections.
- Editing sign-in pages.
- Installing ERPNext on production or deploying.
- A rich-text editor.

## Anti-goals
- Visitors see any trace of editing (bars, outlines, extra requests) or a slower page.
- An edit that breaks the page layout (unescaped HTML, scripts) or that wipes content when saved empty.
- Losing a demo request anywhere in the pipeline.

## Constraints
- Frappe v16, ERPNext v16. Branch `version-16`.
- Pages are Arabic-first RTL with an English LTR copy; each language is edited separately.
- Guest pages must remain cacheable; edits must clear the cache.
- Installing ERPNext on the control site triggers its setup wizard for desk users; the local site must complete it (or it's marked complete) so `/app` stays usable.

## Approaches (for the editing)
1. **On-page edit mode** (picked): edit directly on the live page, content in a DocType with version history. Closest to WordPress; most work (every template text becomes a key).
2. **Settings form in desk + preview link**: simpler and harder to break, but not live editing. Rejected: the user explicitly wants WordPress-style live editing.
3. **Rebuild in Frappe Builder app**: true visual editor but means re-creating the design and adding another app. Rejected as too costly for the gain.

## Left to the builder
- Exact key names, DocType field layout, role name.
- (Settled in planning: Frappe's website page cache is shared by all users, so no editor UI is rendered on the server. Pages always carry harmless `data-*` markers, and the editor script is loaded in the browser only for a signed-in System User.)
- Duplicate-email Lead handling (default: always create a new Lead; sales merges).
- How the edit-mode JS/CSS is loaded (separate asset loaded only for editors).
- Test layout (Frappe unit tests for the API, validation and save permissions; Playwright for layout checks).
