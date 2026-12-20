import json

import frappe
from frappe.model.document import Document
from frappe.website.utils import clear_cache


class WebsiteContent(Document):
	"""Text of one public page in one language. Normally edited on the page itself (editor.py)."""

	def validate(self):
		from revoilo_landingpage.content import store

		try:
			data = json.loads(self.content or "{}") if isinstance(self.content, str) else (self.content or {})
		except ValueError:
			frappe.throw("Content is not valid JSON", frappe.ValidationError)
		if not isinstance(data, dict):
			frappe.throw("Content must be an object", frappe.ValidationError)
		known = store.defaults(self.page, self.lang)
		data = {k: v for k, v in data.items() if k in known}  # keys an older release used are dropped
		self.content = json.dumps(store.clean(self.page, self.lang, data), ensure_ascii=False)

	def on_update(self):
		# Guests get cached pages; drop them once the change is committed, so no request re-caches old text.
		frappe.db.after_commit.add(clear_cache)
