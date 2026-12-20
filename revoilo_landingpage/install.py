import frappe

from revoilo_landingpage.leads import LEAD_SOURCE


def ensure_lead_source() -> None:
	"""Leads from the demo form are marked with the `Website` UTM Source."""
	if not frappe.db.exists("UTM Source", LEAD_SOURCE):
		frappe.get_doc({"doctype": "UTM Source", "__newname": LEAD_SOURCE}).insert(
			ignore_permissions=True
		)


BRAND_NAME = "Revoilo"
ICON = "/assets/revoilo_landingpage/images/icon-256.png"
FAVICON = "/assets/revoilo_landingpage/images/favicon.ico"
_FRAPPE_VALUES = ("Frappe", "ERPNext")
_FRAPPE_ASSETS = ("/assets/frappe/", "/assets/erpnext/")


def _replaceable(value) -> bool:
	"""Empty, or still Frappe's/ERPNext's own: anything else was set on purpose and is kept."""
	return not value or value in _FRAPPE_VALUES or str(value).startswith(_FRAPPE_ASSETS)


def _brand(doctype: str, values: dict) -> None:
	for field, value in values.items():
		if _replaceable(frappe.db.get_single_value(doctype, field)):
			frappe.db.set_single_value(doctype, field, value)


def ensure_brand() -> None:
	"""Revoilo's name, logo, favicon and loading image instead of Frappe's and ERPNext's, and no
	"Sent via ERPNext" line under emails."""
	_brand(
		"Website Settings",
		{"app_name": BRAND_NAME, "app_logo": ICON, "favicon": FAVICON, "splash_image": ICON},
	)
	_brand("System Settings", {"app_name": BRAND_NAME})
	_brand("Navbar Settings", {"app_logo": ICON})
	# Sign-in only (user's decision): no sign-up and no email-link sign-in, on the server as well.
	frappe.db.set_single_value("Website Settings", "disable_signup", 1)
	frappe.db.set_single_value("System Settings", "login_with_email_link", 0)
	# Read from the defaults table by the email builder; the System Settings field mirrors it.
	frappe.db.set_single_value("System Settings", "disable_standard_email_footer", 1)
	frappe.db.set_default("disable_standard_email_footer", 1)


def after_install() -> None:
	ensure_lead_source()
	ensure_brand()


def after_migrate() -> None:
	ensure_lead_source()
	ensure_brand()
