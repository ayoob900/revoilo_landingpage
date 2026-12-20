import frappe

from revoilo_landingpage.leads import LEAD_SOURCE


def ensure_lead_source() -> None:
	"""Leads from the demo form are marked with the `Website` UTM Source."""
	if not frappe.db.exists("UTM Source", LEAD_SOURCE):
		frappe.get_doc({"doctype": "UTM Source", "__newname": LEAD_SOURCE}).insert(
			ignore_permissions=True
		)


def after_install() -> None:
	ensure_lead_source()


def after_migrate() -> None:
	ensure_lead_source()
