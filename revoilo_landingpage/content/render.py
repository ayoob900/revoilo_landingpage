"""Context for the public pages (www/*.py call `page_context`)."""

import hashlib
import re
from functools import lru_cache
from pathlib import Path

from markupsafe import Markup, escape

from revoilo_landingpage.content import store

CONTACT_EMAIL = "ayoub.revoilo@gmail.com"
FONTS = {"ar": "'IBM Plex Sans Arabic', Tahoma, sans-serif", "en": "Inter, system-ui, sans-serif"}
SWITCH_FONTS = {"ar": "'IBM Plex Sans Arabic', sans-serif", "en": "Inter, sans-serif"}
SOCIAL_LABELS = (("linkedin", "LinkedIn"), ("x", "X"), ("instagram", "Instagram"), ("tiktok", "TikTok"))
SHOT_IMAGES = ("catalog.jpg", "quotes.jpg")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def _url(lang: str, page: str) -> str:
	path = {"home": "", "privacy": "privacy", "terms": "terms", "sign-in": "sign-in"}[page]
	if lang == "ar":
		return "/" + path
	return "/en" + ("/" + path if path else "")


def _escaped(value):
	if isinstance(value, str):
		return escape(value)
	if isinstance(value, list):
		return [_escaped(v) for v in value]
	if isinstance(value, dict):
		return {k: _escaped(v) for k, v in value.items()}
	return value


def paragraphs(text: str) -> list[Markup]:
	"""Split a body into paragraphs (blank-line separated), escaped, with email addresses linked."""
	out = []
	for para in (p.strip() for p in (text or "").split("\n\n")):
		if not para:
			continue
		safe = str(escape(para)).replace("\n", "<br>")
		out.append(Markup(_EMAIL.sub(lambda m: f'<a href="mailto:{m.group(0)}">{m.group(0)}</a>', safe)))
	return out


_PUBLIC = Path(__file__).parents[1] / "public"


@lru_cache(maxsize=None)
def asset_version(rel: str) -> str:
	"""Short hash of a public file: a changed file gets a new URL, so browsers can't keep an old copy."""
	return hashlib.sha1((_PUBLIC / rel).read_bytes()).hexdigest()[:10]


def page_context(context, page: str, lang: str) -> None:
	content = store.get_content(page, lang)
	other = "en" if lang == "ar" else "ar"

	def c(key: str):
		# Frappe's web templates don't autoescape, so content is escaped here, once, for every use.
		return _escaped(content[key])

	context.update(
		{
			"c": c,
			"page": page,
			"lang": lang,
			"dir": "rtl" if lang == "ar" else "ltr",
			"font": FONTS[lang],
			"other_lang": other,
			"other_font": SWITCH_FONTS[other],
			"urls": {
				"ar": _url("ar", page),
				"en": _url("en", page),
				"other": _url(other, page),
				"home": _url(lang, "home"),
				"privacy": _url(lang, "privacy"),
				"terms": _url(lang, "terms"),
				"sign_in": _url(lang, "sign-in"),
				"demo": "#demo" if page == "home" else _url(lang, "home") + "#demo",
			},
			"social": {k: escape(v) for k, v in store.social_links().items()},
			"social_labels": SOCIAL_LABELS,
			"contact_email": CONTACT_EMAIL,
			"shot_images": SHOT_IMAGES,
			"editor_js": f"/assets/revoilo_landingpage/js/editor.js?v={asset_version('js/editor.js')}",
			"editor_css": f"/assets/revoilo_landingpage/css/editor.css?v={asset_version('css/editor.css')}",
			"paragraphs": paragraphs,
			"no_breadcrumbs": 1,
		}
	)
	if page == "home":
		context.form_messages = {
			"busy": content["demo.msg_busy"],
			"fail": content["demo.msg_fail"],
			"many": content["demo.msg_many"],
		}
	if page in store.LEGAL_PAGES:
		context.last_updated = store.format_date(store.last_updated(page, lang), lang)
