from revoilo_landingpage.install import disable_erpnext_email_footer


def execute():
	"""Existing sites: switch off the "Sent via ERPNext" email footer once."""
	disable_erpnext_email_footer()
