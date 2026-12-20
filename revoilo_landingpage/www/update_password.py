"""Revoilo page to set a password from a reset link (?key=) or change it when signed in.
Replaces Frappe's /update-password and saves through Frappe's user.update_password."""

import frappe
from frappe.sessions import get_csrf_token

from revoilo_landingpage.content import auth_text

no_cache = 1


def get_context(context):
	args = dict(frappe.local.request.args) if frappe.local.request else {}
	lang = auth_text.lang_from(args)
	key = args.get("key") or ""
	auth_text.page_context(context, "/update-password", lang, {"key": key})
	context.no_header = True
	context.key = key
	context.signed_in = frappe.session.user != "Guest" and not key
	context.csrf_token = get_csrf_token() if frappe.session.user != "Guest" else ""
	context.title = context.t["change_title" if context.signed_in else "set_title"]
	context.login_url = "/login" + ("?lang=en" if lang == "en" else "")
	return context
