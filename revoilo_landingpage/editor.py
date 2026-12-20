"""Load and save page text for the in-page editor. System Managers only."""

import json
from urllib.parse import urlsplit

import frappe
from frappe.sessions import get_csrf_token
from frappe.website.utils import clear_cache

from revoilo_landingpage.content import store

EDITOR_ROLE = "System Manager"

SOCIAL_HOSTS = {
	"linkedin": ("linkedin.com",),
	"x": ("x.com", "twitter.com"),
	"instagram": ("instagram.com",),
	"tiktok": ("tiktok.com",),
}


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
	cleaned = {}
	for key, url in social.items():
		if key not in SOCIAL_HOSTS:
			frappe.throw(f"Unknown link: {key}", frappe.ValidationError)
		url = (url or "").strip() if isinstance(url, str) else None
		if url is None:
			frappe.throw(f"{key} link must be text", frappe.ValidationError)
		if url:
			parts = urlsplit(url)
			host = (parts.hostname or "").lower()
			ok = parts.scheme == "https" and any(host == h or host.endswith("." + h) for h in SOCIAL_HOSTS[key])
			if not ok or len(url) > 300:
				hosts = " or ".join(SOCIAL_HOSTS[key])
				frappe.throw(f"The {key} link must start with https:// and be on {hosts}", frappe.ValidationError)
		cleaned[key] = url
	return cleaned


@frappe.whitelist(methods=["GET"])
def get_page(page: str, lang: str) -> dict:
	frappe.only_for(EDITOR_ROLE)
	return {
		"content": store.get_content(page, lang),
		"social": store.social_links(),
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
	clear_cache()  # guests get cached pages; drop them so the change shows at once

	updated = store.format_date(store.last_updated(page, lang), lang) if page in store.LEGAL_PAGES else None
	return {"ok": True, "last_updated": updated}
