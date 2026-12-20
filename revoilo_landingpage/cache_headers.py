"""Browser caching of the public pages.

Frappe caches rendered pages on the server (cleared when content is saved) and tells browsers they may
reuse a page for 5 minutes. For the editable pages, browsers must ask again each time instead, so an edit
shows on a visitor's next load. The server-side cache still answers those requests quickly.
"""

import frappe

LANDING_PATHS = {"", "ar", "en", "privacy", "terms", "en/privacy", "en/terms"}


def after_request(response, request):
	if (request.path or "").strip("/") not in LANDING_PATHS:
		return
	headers = frappe.local.response_headers
	if headers.get("Cache-Control"):
		headers["Cache-Control"] = "private,no-cache"
