"""Throw-away user for the sign-in page browser checks (auth_check.js). Run from `bench console`:

    from revoilo_landingpage.tests.e2e import auth_setup
    auth_setup.setup()     # prints EMAIL, PASSWORD and a password-reset KEY for the checks
    auth_setup.new_key()   # prints a fresh KEY (a key works once)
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
	new_key()


def new_key() -> None:
	link = frappe.get_doc("User", EMAIL)._reset_password(send_email=False)
	frappe.db.commit()
	print("KEY", link.split("key=", 1)[1])


def teardown() -> None:
	if frappe.db.exists("User", EMAIL):
		frappe.delete_doc("User", EMAIL, ignore_permissions=True, force=True)
	frappe.db.commit()
