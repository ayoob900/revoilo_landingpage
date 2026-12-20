import json
from datetime import date

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import getdate, today

from revoilo_landingpage.content import store


def _wipe():
	frappe.db.delete("Website Content")


class TestStore(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		_wipe()

	def tearDown(self):
		_wipe()

	def test_defaults_match_current_pages(self):
		self.assertEqual(store.defaults("home", "ar")["hero.title"], "من أول عميل محتمل")
		self.assertEqual(store.defaults("home", "en")["hero.title"], "From first lead.")
		for lang in store.LANGS:
			self.assertEqual(len(store.defaults("privacy", lang)["sections"]), 8)
			self.assertEqual(len(store.defaults("terms", lang)["sections"]), 10)

	def test_get_content_overlays_record(self):
		store.save_content("home", "ar", {"hero.title": "X"})
		content = store.get_content("home", "ar")
		self.assertEqual(content["hero.title"], "X")
		defaults = store.defaults("home", "ar")
		for key, value in defaults.items():
			if key != "hero.title":
				self.assertEqual(content[key], value, key)
		self.assertEqual(store.get_content("home", "en")["hero.title"], "From first lead.")

	def test_unknown_and_stale_keys(self):
		# A record saved by an older release: written directly, as later validation would refuse it.
		doc = frappe.get_doc(
			{
				"doctype": "Website Content",
				"page": "home",
				"lang": "ar",
				"content": json.dumps({"gone.key": "x", "faq.items": "not a list"}),
			}
		)
		doc.name = "home-ar"
		doc.db_insert()
		content = store.get_content("home", "ar")
		self.assertNotIn("gone.key", content)
		self.assertEqual(content["faq.items"], store.defaults("home", "ar")["faq.items"])

	def test_clean_rejects(self):
		bad = [
			{"no.such.key": "x"},
			{"hero.title": ""},
			{"hero.title": "   "},
			{"plans.starter.price": ""},
			{"faq.items": []},
			{"faq.items": [{"q": "a"}]},
			{"faq.items": [{"q": "a", "a": "b", "x": "c"}]},
			{"product.extras": "not a list"},
			{"hero.title": ["a"]},
			{"nav.product": "x" * 301},
			{"faq.items": [{"q": "q", "a": "a"}] * 31},
		]
		for values in bad:
			with self.assertRaises(frappe.ValidationError, msg=str(values)[:80]):
				store.clean("home", "ar", values)

	def test_clean_strips_newlines_in_single_line_fields(self):
		cleaned = store.clean(
			"home",
			"ar",
			{"hero.title": "a\nb", "faq.items": [{"q": "q\nq", "a": "line1\nline2"}]},
		)
		self.assertEqual(cleaned["hero.title"], "a b")
		self.assertEqual(cleaned["faq.items"][0], {"q": "q q", "a": "line1\nline2"})

	def test_clean_drops_control_characters(self):
		cleaned = store.clean("home", "ar", {"hero.title": "a\x00b\u200bc"})
		self.assertEqual(cleaned["hero.title"], "abc")

	def test_prices_are_text(self):
		self.assertEqual(store.defaults("home", "ar")["plans.starter.price"], "$16.99")
		self.assertEqual(store.defaults("home", "ar")["plans.growth.price"], "$24.99")
		store.save_content("home", "ar", {"plans.starter.price": "١٩٫٩٩ ر.س", "plans.enterprise.period": ""})
		content = store.get_content("home", "ar")
		self.assertEqual(content["plans.starter.price"], "١٩٫٩٩ ر.س")
		self.assertEqual(content["plans.enterprise.period"], "")

	def test_save_keeps_keys_not_in_payload(self):
		store.save_content("home", "ar", {"hero.title": "A"})
		store.save_content("home", "ar", {"hero.badge": "B"})
		content = store.get_content("home", "ar")
		self.assertEqual((content["hero.title"], content["hero.badge"]), ("A", "B"))

	def test_legal_save_sets_last_updated(self):
		self.assertEqual(store.last_updated("privacy", "en"), date(2026, 12, 20))
		sections = store.defaults("privacy", "en")["sections"]
		store.save_content("privacy", "en", {"sections": sections[:7]})
		self.assertEqual(store.last_updated("privacy", "en"), getdate(today()))
		self.assertEqual(store.last_updated("terms", "en"), date(2026, 12, 20))
		self.assertEqual(len(store.get_content("privacy", "en")["sections"]), 7)

	def test_format_date(self):
		self.assertEqual(store.format_date(date(2026, 12, 20), "ar"), "20 ديسمبر 2026")
		self.assertEqual(store.format_date(date(2026, 12, 20), "en"), "20 December 2026")

	def test_social_links_default_empty(self):
		self.assertEqual(store.social_links(), {"linkedin": "", "x": "", "instagram": "", "tiktok": ""})

	def test_unknown_page_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			store.clean("blog", "ar", {})
		with self.assertRaises(frappe.ValidationError):
			store.clean("home", "fr", {})

	def test_line_breaks_only_where_the_page_shows_them(self):
		# Only FAQ answers (pre-line) and legal sections (paragraphs) display line breaks.
		self.assertEqual(store.MULTILINE_FIELDS, {"a", "body"})
		cleaned = store.clean(
			"home",
			"ar",
			{
				"hero.lead": "one\ntwo",
				"plans.starter.desc": "one\ntwo",
				"product.cards": [{"title": "t", "text": "one\ntwo"}] * 4,
			},
		)
		self.assertEqual(cleaned["hero.lead"], "one two")
		self.assertEqual(cleaned["plans.starter.desc"], "one two")
		self.assertEqual(cleaned["product.cards"][0]["text"], "one two")
		self.assertEqual(store.clean("privacy", "ar", {"sections": [{"title": "t", "body": "p1\n\np2"}]})["sections"][0]["body"], "p1\n\np2")

	def test_clean_keeps_arabic_marks_and_joiners(self):
		# U+061C Arabic letter mark, U+200C ZWNJ, U+200D ZWJ (emoji sequences) are meaningful; ZWSP is not.
		value = "a\u061cb\u200cc\u200dd\u200ee\u200ff"
		self.assertEqual(store.clean("home", "ar", {"hero.title": value + "\u200b"})["hero.title"], value)

	def _old_record(self, content):
		doc = frappe.get_doc({"doctype": "Website Content", "page": "home", "lang": "ar", "content": json.dumps(content)})
		doc.name = "home-ar"
		doc.db_insert()

	def test_list_edits_survive_a_new_item_field(self):
		# A later release adds field "a" to FAQ items: edited questions stay, the new field shows its default.
		defaults = store.defaults("home", "ar")["faq.items"]
		self._old_record({"faq.items": [{"q": "Edited Q1"}, {"q": "Edited Q2"}] + [{"q": "Extra"}] * (len(defaults) - 1)})
		items = store.get_content("home", "ar")["faq.items"]
		self.assertEqual(items[0], {"q": "Edited Q1", "a": defaults[0]["a"]})
		self.assertEqual(items[1], {"q": "Edited Q2", "a": defaults[1]["a"]})
		self.assertEqual(items[-1], {"q": "Extra", "a": ""})  # beyond the defaults: empty until the editor fills it

	def test_list_edits_survive_a_removed_item_field(self):
		self._old_record({"faq.items": [{"q": "Edited", "a": "Answer", "old": "gone"}]})
		self.assertEqual(store.get_content("home", "ar")["faq.items"], [{"q": "Edited", "a": "Answer"}])

	def test_list_with_no_known_field_falls_back_to_defaults(self):
		self._old_record({"faq.items": [{"old": "x"}]})
		self.assertEqual(store.get_content("home", "ar")["faq.items"], store.defaults("home", "ar")["faq.items"])
