import frappe
from frappe.tests import IntegrationTestCase
from werkzeug.datastructures import Headers

from revoilo_landingpage import cache_headers

FRAPPE_DEFAULT = "private,max-age=300,stale-while-revalidate=10800"


class _Request:
	def __init__(self, path):
		self.path = path


class TestCacheHeaders(IntegrationTestCase):
	def _run(self, path, value=FRAPPE_DEFAULT):
		frappe.local.response_headers = Headers({"Cache-Control": value} if value else {})
		cache_headers.after_request(response=None, request=_Request(path))
		return frappe.local.response_headers.get("Cache-Control")

	def test_landing_pages_revalidate_every_time(self):
		# Browsers must ask the server again, so an edit shows on the visitor's next load.
		for path in ("/", "/ar", "/en", "/en/", "/privacy", "/terms", "/en/privacy", "/en/terms"):
			self.assertEqual(self._run(path), "private,no-cache", path)

	def test_other_routes_untouched(self):
		self.assertEqual(self._run("/blog/post"), FRAPPE_DEFAULT)
		self.assertEqual(self._run("/assets/x.css"), FRAPPE_DEFAULT)
		self.assertIsNone(self._run("/en", value=None))  # nothing set: Frappe's no-store default applies later
