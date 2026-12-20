"""Revoilo "page not found" (replaces Frappe's 404 page). English for /en/ addresses, Arabic otherwise."""

import frappe

from revoilo_landingpage.content import auth_text

no_cache = 1


def get_context(context):
	path = (frappe.local.request.path if frappe.local.request else "") or ""
	lang = "en" if path.strip("/").split("/", 1)[0] == "en" else "ar"
	auth_text.page_context(context, "/", lang, {})
	context.switch_url = ""  # the missing page has no other-language version
	context.http_status_code = 404
	context.no_header = True
	context.title = context.t["not_found_title"]
	return context
