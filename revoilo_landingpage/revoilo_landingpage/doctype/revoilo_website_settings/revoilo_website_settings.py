import frappe
from frappe.model.document import Document
from frappe.website.utils import clear_cache


class RevoiloWebsiteSettings(Document):
	"""Footer social links of the public website."""

	def validate(self):
		from revoilo_landingpage.content import store

		for key in store.SOCIAL:
			self.set(f"{key}_url", store.check_social_url(key, self.get(f"{key}_url")))

	def on_update(self):
		frappe.db.after_commit.add(clear_cache)
