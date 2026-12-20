from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from revoilo_landingpage import api, leads

REQUEST = {
	"full_name": "سارة أحمد العتيبي",
	"company": "شركة اختبار",
	"email": "t1@example.com",
	"phone": "+966500000000",
	"team_size": "21+",
	"plan": "starter",
	"lang": "ar",
}


def _form(**overrides):
	"""Arguments for `api.request_demo` as the page form sends them."""
	kwargs = {k: v for k, v in REQUEST.items()}
	kwargs.update(elapsed=10)
	kwargs.update(overrides)
	return kwargs


TEST_EMAIL_DOMAIN = "@lp-test.example.com"


def _email(tag):
	return f"{tag}-{frappe.generate_hash(length=8)}{TEST_EMAIL_DOMAIN}"


def _cleanup():
	"""`request_demo` commits, so rollback alone can't undo what the tests create."""
	for name in frappe.get_all("Lead", {"email_id": ("like", f"%{TEST_EMAIL_DOMAIN}")}, pluck="name"):
		frappe.db.delete("Comment", {"reference_doctype": "Lead", "reference_name": name})
		frappe.delete_doc("Lead", name, force=True, ignore_permissions=True)
	frappe.db.delete("Error Log", {"method": ("like", "Demo request not saved as Lead: %")})
	frappe.db.commit()


class LeadTestCase(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		_cleanup()
		self.request = dict(REQUEST, email=_email("t"))

	def tearDown(self):
		frappe.set_user("Administrator")
		_cleanup()


def _notes(lead_name):
	return [row.note for row in frappe.get_doc("Lead", lead_name).notes]


class TestSaveRequest(LeadTestCase):
	def test_request_creates_lead(self):
		name = leads.save_request(dict(self.request))
		lead = frappe.get_doc("Lead", name)
		self.assertEqual(lead.first_name, "سارة")
		self.assertEqual(lead.last_name, "أحمد العتيبي")
		self.assertEqual(lead.company_name, "شركة اختبار")
		self.assertEqual(lead.email_id, self.request["email"])
		self.assertEqual(lead.mobile_no, "+966500000000")
		self.assertEqual(lead.status, "Lead")
		self.assertEqual(lead.request_type, "Product Enquiry")
		self.assertEqual(lead.utm_source, "Website")
		notes = _notes(name)
		self.assertEqual(len(notes), 1)
		for text in ("21+", "starter", "ar"):
			self.assertIn(text, notes[0])

	def test_repeat_email_adds_comment_without_changing_lead(self):
		first = leads.save_request(dict(self.request))
		modified = frappe.db.get_value("Lead", first, "modified")
		second = leads.save_request(dict(self.request, plan="growth"))
		self.assertEqual(first, second)
		self.assertEqual(frappe.db.count("Lead", {"email_id": self.request["email"]}), 1)
		self.assertEqual(len(_notes(first)), 1)
		self.assertEqual(frappe.db.get_value("Lead", first, "modified"), modified)
		comments = frappe.get_all(
			"Comment",
			{"reference_doctype": "Lead", "reference_name": first, "comment_type": "Comment"},
			pluck="content",
		)
		self.assertEqual(len(comments), 1)
		self.assertIn("growth", comments[0])

	def test_note_escapes_visitor_text(self):
		name = leads.save_request(dict(self.request, company='<img src=x onerror="alert(1)">'))
		note = _notes(name)[0]
		self.assertNotIn("<img", note)
		self.assertIn("&lt;img", note)

	def test_single_word_name(self):
		name = leads.save_request(dict(self.request, full_name="Ahmad"))
		lead = frappe.get_doc("Lead", name)
		self.assertEqual(lead.first_name, "Ahmad")
		self.assertFalse(lead.last_name)


class TestRequestDemo(LeadTestCase):
	def setUp(self):
		super().setUp()
		frappe.cache.delete_value(frappe.cache.make_key("revoilo_landingpage:demo_requests_this_hour"))
		frappe.set_user("Guest")

	def _error_logs(self):
		return frappe.db.count("Error Log")

	def test_api_keeps_request_when_email_fails(self):
		E = {"t3": _email("t3")}
		before = self._error_logs()
		with patch("frappe.sendmail", side_effect=Exception("smtp down")):
			result = api.request_demo(**_form(email=E["t3"]))
		self.assertEqual(result, {"ok": True})
		self.assertTrue(frappe.db.exists("Lead", {"email_id": E["t3"]}))
		self.assertEqual(self._error_logs(), before)

	def test_api_new_values(self):
		E = {"t4": _email("t4"), "t5": _email("t5")}
		with patch("frappe.sendmail"):
			api.request_demo(**_form(email=E["t4"]))
			api.request_demo(**_form(email=E["t5"], team_size="20+", plan="basic"))
		new = frappe.get_doc("Lead", {"email_id": E["t4"]}).notes[0].note
		self.assertIn("21+", new)
		self.assertIn("starter", new)
		old = frappe.get_doc("Lead", {"email_id": E["t5"]}).notes[0].note
		self.assertNotIn("20+", old)
		self.assertNotIn("basic", old)
		self.assertIn("undecided", old)

	def test_api_lead_failure_falls_back_to_error_log(self):
		E = {"t6": _email("t6")}
		with (
			patch("revoilo_landingpage.leads.save_request", side_effect=Exception("db down")),
			patch("frappe.sendmail") as sendmail,
		):
			result = api.request_demo(**_form(email=E["t6"]))
		self.assertEqual(result, {"ok": True})
		self.assertTrue(frappe.db.exists("Error Log", {"method": "Demo request not saved as Lead: شركة اختبار"}))
		sendmail.assert_called_once()

	def test_lead_and_email_failure_keeps_error_log(self):
		"""Needs real transactions: the test runner turns commit and rollback into no-ops."""
		E = {"t7": _email("t7")}
		saved = frappe.db._disable_transaction_control
		frappe.db._disable_transaction_control = 0
		try:
			frappe.db.commit()
			with (
				patch("revoilo_landingpage.leads.save_request", side_effect=Exception("db down")),
				patch("frappe.sendmail", side_effect=Exception("smtp down")),
			):
				result = api.request_demo(**_form(email=E["t7"]))
			self.assertEqual(result, {"ok": True})
			frappe.db.rollback()  # the request is over: only what was committed counts
			count = frappe.db.sql(
				"select count(*) from `tabError Log` where method=%s", "Demo request not saved as Lead: شركة اختبار"
			)[0][0]
			self.assertEqual(count, 1)
		finally:
			frappe.set_user("Administrator")
			_cleanup()  # commits for real while transaction control is on
			frappe.db._disable_transaction_control = saved
