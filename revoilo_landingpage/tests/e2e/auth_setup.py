"""Throw-away user for the sign-in page browser checks (auth_check.js). Run from `bench console`:

    from revoilo_landingpage.tests.e2e import auth_setup
    auth_setup.setup()     # prints EMAIL and PASSWORD for the checks
    auth_setup.teardown()  # deletes the user
"""

import frappe
from frappe.utils.password import update_password

EMAIL = "lp-auth-test@example.com"


def setup() -> None:
	teardown()
	user = frappe.get_doc(
		{
			"doctype": "User",
			"email": EMAIL,
			"first_name": "Auth",
			"last_name": "Check",
			"send_welcome_email": 0,
			"user_type": "System User",
			"roles": [{"role": "Sales User"}],
		}
	).insert(ignore_permissions=True)
	password = frappe.generate_hash(length=14) + "!7"
	update_password(user.name, password)
	frappe.db.commit()
	print("EMAIL", EMAIL)
	print("PASSWORD", password)


def teardown() -> None:
	if frappe.db.exists("User", EMAIL):
		frappe.delete_doc("User", EMAIL, ignore_permissions=True, force=True)
	frappe.db.commit()
