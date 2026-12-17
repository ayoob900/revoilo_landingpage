"""Public endpoints for the Revoilo landing page."""

import json

import frappe
from frappe.rate_limiter import rate_limit
from frappe.utils import cint, escape_html, validate_email_address

# Who receives demo requests. Override per site with `demo_request_recipients` in site_config.json.
DEFAULT_RECIPIENTS = ["ayoub.revoilo@gmail.com"]

TEAM_SIZES = {"1-5", "6-20", "20+"}
PLANS = {"undecided", "basic", "growth", "enterprise"}

MIN_FILL_SECONDS = 3  # humans need longer than this to fill the form
MAX_EMAILS_PER_HOUR = 50  # email ceiling per site; requests beyond it are kept, not emailed
MAX_SAVED_PER_HOUR = 500  # hard ceiling per site; beyond it requests are refused

LABELS = {
	"full_name": "Full name",
	"company": "Company",
	"email": "Work email",
	"phone": "Mobile",
	"team_size": "Sales team size",
	"plan": "Plan of interest",
	"lang": "Page language",
}


def _clean(value, max_len):
	value = (value or "").strip()
	# No control characters (blocks header injection and junk); keep it short.
	value = "".join(ch for ch in value if ch.isprintable())
	return value[:max_len]


def _requests_this_hour():
	key = frappe.cache.make_key("revoilo_landingpage:demo_requests_this_hour")  # per site
	count = frappe.cache.incrby(key, 1)
	if count == 1:
		frappe.cache.expire(key, 3600)
	return count


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=60 * 60)  # 5 requests per hour per IP
def request_demo(
	full_name=None,
	company=None,
	email=None,
	phone=None,
	team_size=None,
	plan=None,
	lang="ar",
	website=None,  # honeypot: hidden from people, bots fill it in
	elapsed=None,  # seconds between page load and submit
):
	# Spam traps: answer as if it worked so bots learn nothing.
	if website or cint(elapsed) < MIN_FILL_SECONDS:
		return {"ok": True}

	data = {
		"full_name": _clean(full_name, 120),
		"company": _clean(company, 160),
		"email": _clean(email, 200).lower(),
		"phone": _clean(phone, 30),
		"team_size": _clean(team_size, 10),
		"plan": _clean(plan, 20),
		"lang": "en" if lang == "en" else "ar",
	}

	if not (data["full_name"] and data["company"] and data["email"]):
		frappe.throw("Missing required fields", frappe.ValidationError)
	if not validate_email_address(data["email"]):
		frappe.throw("Invalid email address", frappe.ValidationError)
	if data["phone"] and not all(ch.isdigit() or ch in "+ -()" for ch in data["phone"]):
		frappe.throw("Invalid phone number", frappe.ValidationError)
	if data["team_size"] not in TEAM_SIZES:
		data["team_size"] = ""
	if data["plan"] not in PLANS:
		data["plan"] = "undecided"

	recipients = frappe.conf.get("demo_request_recipients") or DEFAULT_RECIPIENTS
	rows = "".join(
		f"<tr><td style='padding:6px 12px;color:#606575'>{label}</td>"
		f"<td style='padding:6px 12px'><b>{escape_html(data[key]) or '-'}</b></td></tr>"
		for key, label in LABELS.items()
	)
	subject = f"Demo request: {data['company']} ({data['full_name']})"
	count = _requests_this_hour()
	if count > MAX_SAVED_PER_HOUR:
		# Flood: stop writing to the database at all.
		frappe.throw("Too many requests", frappe.TooManyRequestsError)
	if count > MAX_EMAILS_PER_HOUR:
		# Unusual volume: still accept real visitors, just stop emailing and keep the request.
		_keep_request(data, "Demo request not emailed (hourly email limit reached)")
		return {"ok": True}
	try:
		frappe.sendmail(
			recipients=recipients,
			subject=subject,
			message=f"<p>New demo request from the Revoilo website.</p><table>{rows}</table>",
			reply_to=data["email"],
		)
	except Exception:
		# Email is not set up or failed: keep the request in the Error Log so it is never lost,
		# and still thank the visitor.
		frappe.db.rollback()
		frappe.clear_messages()  # do not leak server setup messages to the visitor
		_keep_request(data, "Demo request not emailed", frappe.get_traceback())
	return {"ok": True}


def _keep_request(data, reason, details=""):
	"""Save a demo request in the Error Log so it is never lost."""
	frappe.log_error(
		title=f"{reason}: {data['company']}"[:140],
		message=json.dumps(data, ensure_ascii=False, indent=2) + ("\n\n" + details if details else ""),
	)
