from pathlib import Path

import frappe
from frappe.tests import IntegrationTestCase

from revoilo_landingpage import install

WS, SS, NB = "Website Settings", "System Settings", "Navbar Settings"
FIELDS = {
	WS: ("app_name", "app_logo", "favicon", "splash_image", "disable_signup"),
	SS: ("app_name", "disable_standard_email_footer", "login_with_email_link"),
	NB: ("app_logo",),
}


class TestBrand(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.saved = {dt: {f: frappe.db.get_single_value(dt, f) for f in fields} for dt, fields in FIELDS.items()}
		self.saved_default = frappe.db.get_default("disable_standard_email_footer")

	def tearDown(self):
		for dt, values in self.saved.items():
			frappe.db.set_single_value(dt, values)
		frappe.db.set_default("disable_standard_email_footer", self.saved_default)

	def test_sets_brand_over_frappe_defaults(self):
		frappe.db.set_single_value(
			WS, {"app_name": "ERPNext", "app_logo": "/assets/erpnext/images/erpnext-logo.svg", "favicon": "", "splash_image": ""}
		)
		frappe.db.set_single_value(SS, {"app_name": "Frappe", "disable_standard_email_footer": 0})
		frappe.db.set_single_value(NB, "app_logo", "")
		frappe.db.set_default("disable_standard_email_footer", 0)
		install.ensure_brand()
		self.assertEqual(frappe.db.get_single_value(WS, "app_name"), "Revoilo")
		self.assertEqual(frappe.db.get_single_value(WS, "app_logo"), install.ICON)
		self.assertEqual(frappe.db.get_single_value(WS, "favicon"), install.FAVICON)
		self.assertEqual(frappe.db.get_single_value(WS, "splash_image"), install.ICON)
		self.assertEqual(frappe.db.get_single_value(SS, "app_name"), "Revoilo")
		self.assertEqual(frappe.db.get_single_value(NB, "app_logo"), install.ICON)
		self.assertTrue(int(frappe.db.get_default("disable_standard_email_footer") or 0))
		self.assertTrue(frappe.db.get_single_value(SS, "disable_standard_email_footer"))

	def test_keeps_team_choices(self):
		frappe.db.set_single_value(WS, {"favicon": "/files/our.ico", "app_name": "Revoilo KSA", "splash_image": "/files/splash.png"})
		install.ensure_brand()
		self.assertEqual(frappe.db.get_single_value(WS, "favicon"), "/files/our.ico")
		self.assertEqual(frappe.db.get_single_value(WS, "app_name"), "Revoilo KSA")
		self.assertEqual(frappe.db.get_single_value(WS, "splash_image"), "/files/splash.png")

	def test_brand_files_exist(self):
		public = Path(__file__).parents[1] / "public"
		for url in (install.ICON, install.FAVICON):
			self.assertTrue((public / url.split("/assets/revoilo_landingpage/", 1)[1]).is_file(), url)

	def test_sign_in_only_on_the_server(self):
		# Sign-up and email-link sign-in are off on the server too, not only hidden on the page.
		frappe.db.set_single_value(WS, "disable_signup", 0)
		frappe.db.set_single_value(SS, "login_with_email_link", 1)
		install.ensure_brand()
		self.assertEqual(frappe.db.get_single_value(WS, "disable_signup"), 1)
		self.assertEqual(frappe.db.get_single_value(SS, "login_with_email_link"), 0)
