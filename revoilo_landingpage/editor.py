"""Load and save page text for the in-page editor. System Managers only."""

import json
import frappe
from frappe.sessions import get_csrf_token

from revoilo_landingpage.content import store

EDITOR_ROLE = "System Manager"

def _json(value, what: str):
	if value in (None, ""):
		return {}
	try:
		parsed = json.loads(value) if isinstance(value, str) else value
	except ValueError:
		frappe.throw(f"{what} is not valid JSON", frappe.ValidationError)
	if not isinstance(parsed, dict):
		frappe.throw(f"{what} must be an object", frappe.ValidationError)
	return parsed


def _clean_social(social: dict) -> dict:
	return {key: store.check_social_url(key, url) for key, url in social.items()}


@frappe.whitelist(methods=["GET"])
def get_page(page: str, lang: str) -> dict:
	frappe.only_for(EDITOR_ROLE)
	return {
		"content": store.get_content(page, lang),
		"social": store.social_links(),
		"rules": store.rules(page, lang),
		"csrf_token": get_csrf_token(),
	}


@frappe.whitelist(methods=["POST"])
def save_page(page: str, lang: str, content: str, social: str | None = None) -> dict:
	frappe.only_for(EDITOR_ROLE)
	# Check everything before writing anything, so a bad field never leaves a half-saved page.
	values = store.clean(page, lang, _json(content, "Content"))
	links = _clean_social(_json(social, "Links"))

	if values:
		store.save_content(page, lang, values)
	if links:
		settings = frappe.get_single(store.SETTINGS)
		for key, url in links.items():
			settings.set(f"{key}_url", url)
		settings.save()
	# Both doctypes clear the website cache after commit (see their on_update).

	updated = store.format_date(store.last_updated(page, lang), lang) if page in store.LEGAL_PAGES else None
	return {"ok": True, "last_updated": updated}
