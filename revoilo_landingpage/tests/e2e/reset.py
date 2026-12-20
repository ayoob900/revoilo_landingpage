"""Reset website content after the in-page editor checks (local sites only)."""

import frappe
from frappe.website.utils import clear_cache

from revoilo_landingpage.content import store


def run():
	frappe.db.delete("Website Content")
	frappe.db.set_single_value(store.SETTINGS, {f"{k}_url": "" for k in store.SOCIAL})
	frappe.db.commit()
	clear_cache()
	print("reset")
