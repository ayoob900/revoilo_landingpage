import json

import frappe
from frappe.tests import IntegrationTestCase

from revoilo_landingpage import editor
from revoilo_landingpage.content import store

WEB_USER = "lp-web-user@lp-test.example.com"
LINKEDIN = "https://www.linkedin.com/company/revoilo"


def _reset():
	frappe.db.delete("Website Content")
	settings = frappe.get_single(store.SETTINGS)
	for key in store.SOCIAL:
		settings.set(f"{key}_url", "")
	settings.save(ignore_permissions=True)


class TestEditor(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not frappe.db.exists("User", WEB_USER):
			frappe.get_doc(
				{"doctype": "User", "email": WEB_USER, "first_name": "Web", "user_type": "Website User", "send_welcome_email": 0}
			).insert(ignore_permissions=True)

	def setUp(self):
		frappe.set_user("Administrator")
		_reset()

	def tearDown(self):
		frappe.set_user("Administrator")
		_reset()

	def _save(self, page="home", lang="ar", content=None, social=None):
		return editor.save_page(
			page, lang, json.dumps(content or {}), json.dumps(social) if social is not None else None
		)

	def test_guest_and_website_user_are_refused(self):
		for user in ("Guest", WEB_USER):
			frappe.set_user(user)
			with self.assertRaises(frappe.PermissionError, msg=user):
				editor.get_page("home", "ar")
			with self.assertRaises(frappe.PermissionError, msg=user):
				self._save(content={"hero.title": "x"})
		frappe.set_user("Administrator")
		self.assertEqual(store.get_content("home", "ar")["hero.title"], "من أول عميل محتمل")

	def test_get_page(self):
		result = editor.get_page("home", "en")
		self.assertEqual(result["content"]["hero.title"], "From first lead.")
		self.assertEqual(result["social"]["linkedin"], "")
		self.assertTrue(result["csrf_token"])

	def test_save_content_and_social(self):
		result = self._save(
			content={"hero.title": "جديد", "plans.starter.price": "$19.99"},
			social={"linkedin": LINKEDIN},
		)
		self.assertTrue(result["ok"])
		self.assertIsNone(result["last_updated"])
		content = store.get_content("home", "ar")
		self.assertEqual((content["hero.title"], content["plans.starter.price"]), ("جديد", "$19.99"))
		self.assertEqual(store.social_links()["linkedin"], LINKEDIN)

	def test_legal_save_returns_last_updated(self):
		sections = store.defaults("terms", "en")["sections"]
		result = self._save("terms", "en", content={"sections": sections})
		self.assertEqual(result["last_updated"], store.format_date(store.last_updated("terms", "en"), "en"))

	def test_bad_social_url_saves_nothing(self):
		bad = [
			{"linkedin": "https://evil.com/x"},
			{"linkedin": "http://www.linkedin.com/company/revoilo"},
			{"x": "javascript:alert(1)"},
			{"instagram": "https://instagram.com.evil.com/a"},
			{"facebook": "https://facebook.com/a"},
		]
		for social in bad:
			with self.assertRaises(frappe.ValidationError, msg=str(social)):
				self._save(content={"hero.title": "يجب ألا يُحفظ"}, social=social)
		self.assertEqual(store.get_content("home", "ar")["hero.title"], "من أول عميل محتمل")
		self.assertEqual(store.social_links()["linkedin"], "")

	def test_social_hosts_accepted(self):
		social = {
			"linkedin": LINKEDIN,
			"x": "https://twitter.com/revoilo",
			"instagram": "https://instagram.com/revoilo",
			"tiktok": "https://www.tiktok.com/@revoilo",
		}
		self._save(social=social)
		self.assertEqual(store.social_links(), social)
		self._save(social={"x": "https://x.com/revoilo"})
		self.assertEqual(store.social_links()["x"], "https://x.com/revoilo")
		self._save(social={"x": ""})
		self.assertEqual(store.social_links()["x"], "")

	def test_bad_content_saves_nothing(self):
		with self.assertRaises(frappe.ValidationError):
			self._save(content={"hero.title": ""}, social={"linkedin": LINKEDIN})
		self.assertEqual(store.social_links()["linkedin"], "")

	def test_save_clears_page_cache(self):
		frappe.cache.set_value("website_page::ar", {"en": "old"})
		self._save(content={"hero.title": "جديد"})
		frappe.db.after_commit.run()  # cleared once the save is committed, so no request re-caches old text
		self.assertIsNone(frappe.cache.get_value("website_page::ar"))


class TestDeskEdits(IntegrationTestCase):
	"""Both doctypes can also be edited in the desk: same checks, and the page cache is cleared."""

	def setUp(self):
		frappe.set_user("Administrator")
		_reset()

	def tearDown(self):
		_reset()

	def test_settings_reject_unsafe_urls(self):
		bad = [
			("linkedin_url", "javascript:alert(1)"),
			("x_url", 'https://x.com/a" onmouseover="alert(1)'),
			("instagram_url", "https://evil.com/a"),
			("tiktok_url", "https://www.tiktok.com/@a b"),
		]
		for field, url in bad:
			settings = frappe.get_single(store.SETTINGS)
			settings.set(field, url)
			with self.assertRaises(frappe.ValidationError, msg=url):
				settings.save()

	def test_settings_accept_good_urls(self):
		settings = frappe.get_single(store.SETTINGS)
		settings.linkedin_url = LINKEDIN
		settings.save()
		self.assertEqual(store.social_links()["linkedin"], LINKEDIN)

	def test_website_content_desk_edit_is_validated(self):
		doc = frappe.new_doc("Website Content")
		doc.page, doc.lang = "home", "ar"
		doc.content = json.dumps({"plans.starter.price": ""})
		with self.assertRaises(frappe.ValidationError):
			doc.insert()

	def test_desk_save_clears_cache_after_commit(self):
		for save in (
			lambda: store.save_content("home", "ar", {"hero.title": "X"}),
			lambda: frappe.get_single(store.SETTINGS).save(),
		):
			frappe.cache.set_value("website_page::ar", {"ar": "old"})
			save()
			self.assertIsNotNone(frappe.cache.get_value("website_page::ar"), "cleared before commit")
			frappe.db.after_commit.run()
			self.assertIsNone(frappe.cache.get_value("website_page::ar"))


class TestEditorRules(IntegrationTestCase):
	def test_get_page_sends_the_checks_the_browser_runs(self):
		frappe.set_user("Administrator")
		rules = editor.get_page("home", "ar")["rules"]
		self.assertEqual(sorted(rules["multiline"]), ["a", "body"])
		self.assertEqual(rules["max_len"]["a"], 2000)
		self.assertEqual(rules["default_max_len"], 300)
		self.assertIn("plans.enterprise.period", rules["optional"])  # default is empty
		self.assertNotIn("plans.starter.price", rules["optional"])
		self.assertEqual(rules["social_hosts"]["x"], ["x.com", "twitter.com"])
