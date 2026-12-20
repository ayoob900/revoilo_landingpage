import re
from html import unescape

import frappe
from frappe.tests import IntegrationTestCase
from frappe.website.serve import get_response
from frappe.website.utils import clear_cache

from revoilo_landingpage.content import store

PAGES = {
	"/": ("home", "ar"),
	"/en": ("home", "en"),
	"/privacy": ("privacy", "ar"),
	"/en/privacy": ("privacy", "en"),
	"/terms": ("terms", "ar"),
	"/en/terms": ("terms", "en"),
}
LINKEDIN = "https://www.linkedin.com/company/revoilo"


def _reset():
	frappe.db.delete("Website Content")
	frappe.db.set_single_value(store.SETTINGS, {f"{k}_url": "" for k in store.SOCIAL})
	clear_cache()


def _html(path):
	frappe.set_user("Guest")
	try:
		response = get_response(path)
		return response.status_code, response.get_data(as_text=True)
	finally:
		frappe.set_user("Administrator")


class TestRender(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		_reset()

	def tearDown(self):
		frappe.set_user("Administrator")
		_reset()

	def test_pages_render_default_text(self):
		for path, (page, lang) in PAGES.items():
			status, html = _html(path)
			self.assertEqual(status, 200, path)
			title = frappe.utils.escape_html(store.defaults(page, lang)["hero.title"])
			self.assertIn(title, html, path)
			self.assertIn(f'data-page="{page}"', html, path)
			self.assertIn(f'data-lang="{lang}"', html, path)

	def test_every_default_string_is_on_the_page(self):
		"""Nothing from the old pages went missing in the templates."""
		for path, (page, lang) in PAGES.items():
			_, html = _html(path)
			raw, text = unescape(html), unescape(re.sub(r"<[^>]+>", "", html))  # attributes, visible text
			for key, value in store.defaults(page, lang).items():
				values = value if isinstance(value, list) else [value]
				for item in values:
					parts = item.values() if isinstance(item, dict) else [item]
					for part in parts:
						for para in part.split("\n\n"):
							if para:
								self.assertTrue(para in text or para in raw, f"{path} {key}: {para[:40]}")

	def test_no_offscreen_honeypot(self):
		for path in PAGES:
			_, html = _html(path)
			self.assertNotIn("-10000px", html, path)
			self.assertIsNone(re.search(r"(left|right)\s*:\s*-\d", html), path)
		for path in ("/", "/en"):
			_, html = _html(path)
			self.assertRegex(html, r'<div class="lp-hp"[^>]*>\s*<label>Website<input[^>]*name="website"')

	def test_overflow_and_scroll_margin(self):
		for path in PAGES:
			_, html = _html(path)
			self.assertIn("overflow-x: clip", html, path)
			self.assertIn("scroll-margin-top: 88px", html, path)

	def test_mobile_header_and_headline(self):
		_, html = _html("/")
		self.assertIn("@media (max-width: 767px)", html)
		self.assertIn('aria-controls="lp-menu"', html)
		self.assertIn("clamp(34px, 6vw + 12px, 52px)", html)

	def test_form_values(self):
		for path in ("/", "/en"):
			_, html = _html(path)
			for value in ("starter", "21+", "growth", "enterprise", "undecided", "1-5", "6-20"):
				self.assertIn(f'value="{value}"', html, path)
			self.assertNotIn('value="basic"', html)
			self.assertNotIn('value="20+"', html)

	def test_last_updated(self):
		for path, (page, lang) in PAGES.items():
			_, html = _html(path)
			self.assertNotIn("[date]", html)
			self.assertNotIn("[التاريخ]", html)
			if page != "home":
				self.assertIn("20 ديسمبر 2026" if lang == "ar" else "20 December 2026", html, path)

	def test_legal_email_is_linked(self):
		_, html = _html("/en/privacy")
		self.assertIn('<a href="mailto:ayoub.revoilo@gmail.com"', html)

	def test_social_icons(self):
		_, html = _html("/")
		for key in store.SOCIAL:
			self.assertRegex(html, rf'<a [^>]*data-social="{key}"[^>]*hidden')
		frappe.db.set_single_value(store.SETTINGS, "linkedin_url", LINKEDIN)
		clear_cache()
		for path in PAGES:
			_, html = _html(path)
			link = re.search(r'<a [^>]*data-social="linkedin"[^>]*>', html).group(0)
			self.assertIn(f'href="{LINKEDIN}"', link, path)
			self.assertNotIn("hidden", link, path)
			self.assertIn('rel="noopener noreferrer"', link)

	def test_prices(self):
		for path in ("/", "/en"):
			_, html = _html(path)
			self.assertIn("$16.99", html)
			self.assertIn("$24.99", html)
		store.save_content("home", "en", {"plans.growth.price": "$29.99"})
		clear_cache()
		self.assertIn("$29.99", _html("/en")[1])
		self.assertIn("$24.99", _html("/")[1])

	def test_edited_text_is_escaped(self):
		store.save_content("home", "ar", {"hero.title": "<script>x</script>"})
		clear_cache()
		_, html = _html("/")
		self.assertIn("&lt;script&gt;x&lt;/script&gt;", html)
		self.assertNotIn("<script>x</script>", html)

	def test_editor_loader_only(self):
		_, html = _html("/")
		self.assertIn("/assets/revoilo_landingpage/js/editor.js", html)  # loaded by the browser, for editors only
		self.assertIn("system_user=yes", html)
		self.assertNotIn("csrf_token", html)

	def test_social_url_is_escaped_even_if_stored_unchecked(self):
		frappe.db.set_single_value(store.SETTINGS, "x_url", 'https://x.com/a" onmouseover="alert(1)')
		clear_cache()
		_, html = _html("/")
		self.assertNotIn('" onmouseover="alert(1)', html)
		self.assertIn("&#34; onmouseover=&#34;alert(1)", html)

	def test_editor_assets_carry_a_content_version(self):
		# Browsers keep /assets files a long time: a new editor must have a new URL.
		import hashlib
		from pathlib import Path

		public = Path(__file__).parents[1] / "public"
		_, html = _html("/")
		for rel in ("js/editor.js", "css/editor.css"):
			digest = hashlib.sha1((public / rel).read_bytes()).hexdigest()[:10]
			self.assertIn(f"/assets/revoilo_landingpage/{rel}?v={digest}", html)
