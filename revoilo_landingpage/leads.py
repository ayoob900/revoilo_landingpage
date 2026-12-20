"""Demo requests from the website become ERPNext Leads."""

import frappe
from frappe.utils import escape_html, now_datetime

LEAD_SOURCE = "Website"

NOTE_LABELS = {
	"full_name": "Full name",
	"company": "Company",
	"email": "Work email",
	"phone": "Mobile",
	"team_size": "Sales team size",
	"plan": "Plan of interest",
	"lang": "Page language",
}


def _note(data: dict) -> str:
	"""The request as HTML (notes and comments render HTML in the desk), with visitor text escaped."""
	lines = [f"{label}: {escape_html(data.get(key) or '-')}" for key, label in NOTE_LABELS.items()]
	return "<p>Demo request from the website</p><p>" + "<br>".join(lines) + "</p>"


def save_request(data: dict) -> str:
	"""Save a demo request as a Lead and return its name.

	ERPNext refuses a second Lead with the same email, so a repeat request becomes a comment on the
	existing Lead. A visitor can't change a Lead: they only add a comment to it."""
	existing = frappe.db.get_value("Lead", {"email_id": data["email"]}, "name")
	if existing:
		frappe.get_doc(
			{
				"doctype": "Comment",
				"comment_type": "Comment",
				"reference_doctype": "Lead",
				"reference_name": existing,
				"comment_email": data["email"],
				"comment_by": data.get("full_name"),
				"content": _note(data),
			}
		).insert(ignore_permissions=True)
		return existing

	note = {"note": _note(data), "added_by": frappe.session.user, "added_on": now_datetime()}

	first_name, _, last_name = data["full_name"].strip().partition(" ")
	lead = frappe.get_doc(
		{
			"doctype": "Lead",
			"first_name": first_name,
			"last_name": last_name.strip(),
			"company_name": data.get("company"),
			"email_id": data["email"],
			"mobile_no": data.get("phone"),
			"status": "Lead",
			"request_type": "Product Enquiry",
			"utm_source": LEAD_SOURCE if frappe.db.exists("UTM Source", LEAD_SOURCE) else None,
			"notes": [note],
		}
	)
	lead.insert(ignore_permissions=True)
	return lead.name
