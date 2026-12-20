"""Demo requests from the website become ERPNext Leads."""

import frappe
from frappe.utils import now_datetime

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
	lines = [f"{label}: {data.get(key) or '-'}" for key, label in NOTE_LABELS.items()]
	return "Demo request from the website\n" + "\n".join(lines)


def save_request(data: dict) -> str:
	"""Save a demo request as a Lead and return its name.

	ERPNext refuses a second Lead with the same email, so a repeat request is added as a note on the
	existing Lead instead."""
	note = {"note": _note(data), "added_by": "Administrator", "added_on": now_datetime()}
	existing = frappe.db.get_value("Lead", {"email_id": data["email"]}, "name")
	if existing:
		lead = frappe.get_doc("Lead", existing)
		lead.append("notes", note)
		lead.save(ignore_permissions=True)
		return lead.name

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
