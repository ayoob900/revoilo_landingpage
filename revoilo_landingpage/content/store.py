"""Editable text of the public pages.

Each page and language has a defaults file (`defaults/<page>.<lang>.json`) holding the text the site shipped
with. A `Website Content` record named `<page>-<lang>` overrides any of those keys. The defaults decide which
keys exist and what shape each value has, so an old record can never add a key or break a template.

A value is one of: a string; a list of strings; a list of dicts whose keys match the default's first item.
Values are plain text: templates escape them on output, so no HTML is ever stored or rendered from here.
"""

import json
import re
import unicodedata
from datetime import date
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

import frappe
from frappe.utils import getdate, today

PAGES = ("home", "privacy", "terms")
LANGS = ("ar", "en")
LEGAL_PAGES = ("privacy", "terms")
LAUNCH_DATE = date(2026, 12, 20)

# Fields that may hold several lines: only where the page shows line breaks (FAQ answers use
# white-space: pre-line; legal section bodies are split into paragraphs). Every other field is one line.
MULTILINE_FIELDS = {"body", "a"}
MAX_LEN = {"body": 10_000, "a": 2_000, "text": 2_000, "lead": 2_000, "desc": 2_000}
# Invisible characters that carry meaning: LTR/RTL marks, the Arabic letter mark, and the joiners
# used by Arabic/Persian spelling and emoji sequences. Other control/format characters are dropped.
KEPT_FORMAT_CHARS = {"\u200e", "\u200f", "\u061c", "\u200c", "\u200d"}
DEFAULT_MAX_LEN = 300
MAX_ITEMS = 30

MONTHS = {
	"en": [
		"January", "February", "March", "April", "May", "June",
		"July", "August", "September", "October", "November", "December",
	],
	"ar": [
		"يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
		"يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر",
	],
}  # fmt: skip

SOCIAL = ("linkedin", "x", "instagram", "tiktok")
SOCIAL_HOSTS = {
	"linkedin": ("linkedin.com",),
	"x": ("x.com", "twitter.com"),
	"instagram": ("instagram.com",),
	"tiktok": ("tiktok.com",),
}
_UNSAFE_URL_CHARS = re.compile(r"[\s\"'<>`\\]")
SETTINGS = "Revoilo Website Settings"
DOCTYPE = "Website Content"
_DEFAULTS_DIR = Path(__file__).parent / "defaults"


def _check_page(page: str, lang: str) -> None:
	if page not in PAGES or lang not in LANGS:
		frappe.throw(f"Unknown page: {page} ({lang})", frappe.ValidationError)


@lru_cache(maxsize=None)
def _load_defaults(page: str, lang: str) -> str:
	return (_DEFAULTS_DIR / f"{page}.{lang}.json").read_text(encoding="utf-8")


def defaults(page: str, lang: str) -> dict:
	_check_page(page, lang)
	return json.loads(_load_defaults(page, lang))  # a fresh copy each time: callers may change it


def _record_name(page: str, lang: str) -> str:
	return f"{page}-{lang}"


def _stored(page: str, lang: str) -> dict:
	raw = frappe.db.get_value(DOCTYPE, _record_name(page, lang), "content")
	if not raw:
		return {}
	try:
		value = json.loads(raw) if isinstance(raw, str) else raw
	except ValueError:
		return {}
	return value if isinstance(value, dict) else {}


def _fit(value, default):
	"""The stored value made to fit the default's shape, or None if it can't.

	List items whose fields changed in a later release keep their edits: fields no longer used are
	dropped, and a new field takes the default item's text at the same position (empty past the end of
	the defaults, so the editor asks for it on the next save).
	"""
	if isinstance(default, str):
		return value if isinstance(value, str) else None
	if not isinstance(value, list) or not value:
		return None
	if default and isinstance(default[0], dict):
		fields = list(default[0])
		items = []
		for i, item in enumerate(value):
			if not isinstance(item, dict) or not any(isinstance(item.get(f), str) for f in fields):
				return None
			base = default[i] if i < len(default) else {}
			items.append({f: item[f] if isinstance(item.get(f), str) else base.get(f, "") for f in fields})
		return items
	return value if all(isinstance(item, str) for item in value) else None


def get_content(page: str, lang: str) -> dict:
	"""The page's text: defaults, overridden by the saved record where the saved value still fits."""
	content = defaults(page, lang)
	for key, value in _stored(page, lang).items():
		if key in content and (fitted := _fit(value, content[key])) is not None:
			content[key] = fitted
	return content


def rules(page: str, lang: str) -> dict:
	"""The checks `clean` runs that the editor repeats in the browser, to point at the field at fault."""
	base = defaults(page, lang)
	return {
		"multiline": sorted(MULTILINE_FIELDS),
		"max_len": MAX_LEN,
		"default_max_len": DEFAULT_MAX_LEN,
		"optional": sorted(k for k, v in base.items() if v == ""),
		"social_hosts": {k: list(v) for k, v in SOCIAL_HOSTS.items()},
	}


def _text(value, key: str, field: str) -> str:
	if not isinstance(value, str):
		frappe.throw(f"{key} must be text", frappe.ValidationError)
	multiline = field in MULTILINE_FIELDS
	value = value.replace("\r\n", "\n").replace("\r", "\n")
	kept = []
	for ch in value:
		if ch == "\n":
			kept.append("\n" if multiline else " ")
		elif unicodedata.category(ch) in ("Cc", "Cf") and ch not in KEPT_FORMAT_CHARS:
			continue  # control and invisible format characters
		else:
			kept.append(ch)
	value = "".join(kept)
	if multiline:
		lines = [" ".join(line.split()) for line in value.split("\n")]
		value = "\n".join(lines)
		while "\n\n\n" in value:
			value = value.replace("\n\n\n", "\n\n")
		value = value.strip()
	else:
		value = " ".join(value.split())
	limit = MAX_LEN.get(field, DEFAULT_MAX_LEN)
	if len(value) > limit:
		frappe.throw(f"{key} is too long (at most {limit} characters)", frappe.ValidationError)
	return value


def _field(key: str) -> str:
	return key.rsplit(".", 1)[-1]


def _clean_value(key: str, value, default):
	if isinstance(default, str):
		cleaned = _text(value, key, _field(key))
		if not cleaned and default:
			frappe.throw(f"{key} can't be empty", frappe.ValidationError)
		return cleaned
	if not isinstance(value, list) or not 1 <= len(value) <= MAX_ITEMS:
		frappe.throw(f"{key} must be a list of 1 to {MAX_ITEMS} items", frappe.ValidationError)
	if default and isinstance(default[0], dict):
		fields = set(default[0])
		items = []
		for item in value:
			if not isinstance(item, dict) or set(item) != fields:
				frappe.throw(f"Each item of {key} must have: {', '.join(sorted(fields))}", frappe.ValidationError)
			cleaned = {f: _text(item[f], key, f) for f in default[0]}
			if not all(cleaned.values()):
				frappe.throw(f"{key}: an item has an empty field", frappe.ValidationError)
			items.append(cleaned)
		return items
	items = [_text(item, key, _field(key)) for item in value]
	if not all(items):
		frappe.throw(f"{key}: an item is empty", frappe.ValidationError)
	return items


def clean(page: str, lang: str, values: dict) -> dict:
	"""Check and tidy what the editor sends. Raises ValidationError with a readable message."""
	base = defaults(page, lang)
	if not isinstance(values, dict):
		frappe.throw("Content must be an object", frappe.ValidationError)
	unknown = sorted(set(values) - set(base))
	if unknown:
		frappe.throw(f"Unknown content: {', '.join(unknown)}", frappe.ValidationError)
	return {key: _clean_value(key, value, base[key]) for key, value in values.items()}


def save_content(page: str, lang: str, values: dict) -> dict:
	"""Save the given keys (others keep their value) and return the page's merged content."""
	cleaned = clean(page, lang, values)
	name = _record_name(page, lang)
	stored = _stored(page, lang)
	stored = {k: v for k, v in stored.items() if k in defaults(page, lang)}  # drop keys no longer used
	stored.update(cleaned)
	if frappe.db.exists(DOCTYPE, name):
		doc = frappe.get_doc(DOCTYPE, name)
	else:
		doc = frappe.new_doc(DOCTYPE)
		doc.page, doc.lang = page, lang
	doc.content = json.dumps(stored, ensure_ascii=False)
	if page in LEGAL_PAGES:
		doc.last_updated = today()
	doc.save()
	return get_content(page, lang)


def last_updated(page: str, lang: str) -> date:
	value = frappe.db.get_value(DOCTYPE, _record_name(page, lang), "last_updated")
	return getdate(value) if value else LAUNCH_DATE


def format_date(d: date, lang: str) -> str:
	return f"{d.day} {MONTHS[lang][d.month - 1]} {d.year}"


def social_links() -> dict[str, str]:
	return {key: (frappe.db.get_single_value(SETTINGS, f"{key}_url") or "").strip() for key in SOCIAL}


def check_social_url(key: str, url) -> str:
	"""A footer link: empty, or https:// on the network's own domain. Used by the editor and the desk form."""
	if key not in SOCIAL_HOSTS:
		frappe.throw(f"Unknown link: {key}", frappe.ValidationError)
	if url is None:
		return ""
	if not isinstance(url, str):
		frappe.throw(f"The {key} link must be text", frappe.ValidationError)
	url = url.strip()
	if not url:
		return ""
	parts = urlsplit(url)
	host = (parts.hostname or "").lower()
	ok = (
		parts.scheme == "https"
		and any(host == h or host.endswith("." + h) for h in SOCIAL_HOSTS[key])
		and not _UNSAFE_URL_CHARS.search(url)
		and len(url) <= 300
	)
	if not ok:
		hosts = " or ".join(SOCIAL_HOSTS[key])
		frappe.throw(f"The {key} link must start with https:// and be on {hosts}", frappe.ValidationError)
	return url
