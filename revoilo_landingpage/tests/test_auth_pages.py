import re

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import set_request
from frappe.website.serve import get_response

from revoilo_landingpage import install

# Branding that must not appear on the Revoilo sign-in pages.
FORBIDDEN = ("erpnext", "frappe-favicon", "erpnext-logo", "login with email link", "powered by", "/assets/frappe/")


def _page(path, query="", user="Guest"):
	set_request(method="GET", path=path, query_string=query)
	frappe.set_user(user)
	try:
		response = get_response(path)
		return response.status_code, response.get_data(as_text=True), response.headers
	finally:
		frappe.set_user("Administrator")


class AuthPageCase(IntegrationTestCase):
	def assertRevoiloOnly(self, html):
		lower = html.lower()
		for word in FORBIDDEN:
			self.assertNotIn(word, lower)
		# No "Frappe" anywhere, except the API paths and the CSRF header name the page script must use.
		self.assertNotRegex(lower, r"(?<!x-)\bfrappe\b(?![\w.-]*\.(?:core|www)\.)")
		self.assertIn(install.FAVICON, html)
		self.assertIn("/assets/revoilo_landingpage/images/logo.png", html)


class TestLoginPage(AuthPageCase):
	def test_login_is_revoilo_only(self):
		status, html, _ = _page("/login")
		self.assertEqual(status, 200)
		self.assertIn('lang="ar"', html)
		self.assertIn('dir="rtl"', html)
		self.assertRevoiloOnly(html)
		for view in ('data-view="login"', 'data-view="code"'):
			self.assertIn(view, html)
		# Sign-in only: no forgot-password and no sign-up (user's decision).
		for gone in ('data-view="forgot"', "#forgot", "#signup", "reset_password", "sign_up", "#demo"):
			self.assertNotIn(gone, html)

	def test_login_english_keeps_redirect(self):
		status, html, _ = _page("/login", "lang=en&redirect-to=/app/lead")
		self.assertEqual(status, 200)
		self.assertIn('lang="en"', html)
		self.assertIn('dir="ltr"', html)
		self.assertRevoiloOnly(html)
		switch = re.search(r'<a[^>]+data-lang-switch[^>]+href="([^"]+)"', html).group(1)
		self.assertIn("redirect-to=%2Fapp%2Flead", switch)
		self.assertNotIn("lang=en", switch)

	def test_redirect_to_is_sanitized(self):
		_, html, _ = _page("/login", "redirect-to=https://evil.com/x")
		self.assertNotIn("evil.com", html)

	def test_login_html_address_is_revoilo_too(self):
		status, html, _ = _page("/login.html")
		self.assertEqual(status, 200)
		self.assertRevoiloOnly(html)

	def test_signed_in_user_is_forwarded(self):
		status, _, headers = _page("/login", user="Administrator")
		self.assertIn(status, (301, 302, 303, 307))
		self.assertTrue(headers.get("Location"))
		self.assertNotIn("/login", headers.get("Location"))


class TestPasswordAnd404(AuthPageCase):
	def test_update_password_goes_to_login(self):
		# Sign-in only (user's decision): no password page, and Frappe's must not show either.
		for path, query in (("/update-password", "key=abc"), ("/update-password", ""), ("/update-password.html", "key=abc")):
			status, _, headers = _page(path, query)
			self.assertIn(status, (301, 302, 303, 307, 308))
			self.assertTrue(headers.get("Location", "").endswith("/login"), headers.get("Location"))

	def test_404_is_revoilo(self):
		status, html, _ = _page("/no-such-page-xyz")
		self.assertEqual(status, 404)
		self.assertIn('lang="ar"', html)
		self.assertRevoiloOnly(html)
		status, html, _ = _page("/en/no-such-page")
		self.assertEqual(status, 404)
		self.assertIn('lang="en"', html)
		self.assertRevoiloOnly(html)
