"""Revoilo team sign-in. Replaces Frappe's /login (same route; this app's page wins over Frappe's).

Sign-in only (user's decision): no forgot-password, no sign-up. The page signs in through Frappe's own
/api/method/login, so passwords, two-factor codes, rate limits and expired passwords behave as in Frappe.
"""

import frappe
from frappe.apps import get_default_path
from frappe.website.utils import get_home_page
from frappe.www.login import sanitize_redirect

from revoilo_landingpage.content import auth_text

no_cache = 1


def get_context(context):
	args = frappe.local.request.args if frappe.local.request else {}
	redirect_to = sanitize_redirect(args.get("redirect-to"))
	if _path_only(redirect_to).split("?", 1)[0].rstrip("/") in ("/login", "/login.html"):
		redirect_to = None  # back to the sign-in page itself: would loop for a signed-in user

	# A signed-in user is sent on, as Frappe's login page does.
	if frappe.session.user != "Guest":
		if not redirect_to:
			if frappe.session.data.user_type == "Website User":
				redirect_to = get_default_path() or get_home_page()
			else:
				redirect_to = get_default_path() or "/desk"
		if redirect_to != "login":
			frappe.local.flags.redirect_location = redirect_to
			raise frappe.Redirect

	# sanitize_redirect returns a full URL on this host; the page only needs its path.
	redirect_path = _path_only(redirect_to)
	lang = auth_text.lang_from(args)
	auth_text.page_context(context, "/login", lang, {"redirect-to": redirect_path})
	context.no_header = True
	context.title = context.t["login_title"]
	context.redirect_to = redirect_path
	return context


def _path_only(url: str | None) -> str:
	if not url:
		return ""
	from urllib.parse import urlparse

	parts = urlparse(url)
	path = parts.path or "/"
	if not path.startswith("/") or path.startswith("//"):
		return ""
	return path + (f"?{parts.query}" if parts.query else "") + (f"#{parts.fragment}" if parts.fragment else "")
