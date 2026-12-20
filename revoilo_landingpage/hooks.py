app_name = "revoilo_landingpage"
app_title = "Revoilo Landingpage"
app_publisher = "ahmadragheb75@gmail.com"
app_description = "landing page"
app_email = "ahmedragheb@gmail.com "
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "revoilo_landingpage",
# 		"logo": "/assets/revoilo_landingpage/logo.png",
# 		"title": "Revoilo Landingpage",
# 		"route": "/revoilo_landingpage",
# 		"has_permission": "revoilo_landingpage.api.permission.has_app_permission",
# 	}
# ]

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `revoilo_landingpage/dock/revoilo_landingpage/revoilo_landingpage.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/revoilo_landingpage/css/revoilo_landingpage.css"
# app_include_js = "/assets/revoilo_landingpage/js/revoilo_landingpage.js"

# include js, css files in header of web template
# web_include_css = "/assets/revoilo_landingpage/css/revoilo_landingpage.css"
# web_include_js = "/assets/revoilo_landingpage/js/revoilo_landingpage.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "revoilo_landingpage/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_kanban_js = {"doctype" : "public/js/doctype_kanban.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "revoilo_landingpage/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# Arabic landing page (www/ar.html) is the site root; English lives under /en
home_page = "ar"

required_apps = ["erpnext"]

after_install = "revoilo_landingpage.install.after_install"
after_migrate = "revoilo_landingpage.install.after_migrate"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "revoilo_landingpage.utils.jinja_methods",
# 	"filters": "revoilo_landingpage.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "revoilo_landingpage.install.before_install"
# after_install = "revoilo_landingpage.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "revoilo_landingpage.uninstall.before_uninstall"
# after_uninstall = "revoilo_landingpage.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "revoilo_landingpage.utils.before_app_install"
# after_app_install = "revoilo_landingpage.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "revoilo_landingpage.utils.before_app_uninstall"
# after_app_uninstall = "revoilo_landingpage.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "revoilo_landingpage.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "revoilo_landingpage.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "revoilo_landingpage.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["revoilo_landingpage.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"revoilo_landingpage.tasks.all"
# 	],
# 	"daily": [
# 		"revoilo_landingpage.tasks.daily"
# 	],
# 	"hourly": [
# 		"revoilo_landingpage.tasks.hourly"
# 	],
# 	"weekly": [
# 		"revoilo_landingpage.tasks.weekly"
# 	],
# 	"monthly": [
# 		"revoilo_landingpage.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "revoilo_landingpage.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "revoilo_landingpage.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "revoilo_landingpage.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "revoilo_landingpage.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["revoilo_landingpage.utils.before_request"]
after_request = ["revoilo_landingpage.cache_headers.after_request"]

# Sign-in only on revoilo.com: no password page. Without this, Frappe's own /update-password would show.
# The source is a regex; Frappe also serves www pages at their .html address.
website_redirects = [{"source": r"/update-password(\.html)?", "target": "/login", "redirect_http_status": 302}]

# Job Events
# ----------
# before_job = ["revoilo_landingpage.utils.before_job"]
# after_job = ["revoilo_landingpage.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"revoilo_landingpage.auth.validate"
# ]

# on_social_login = "revoilo_landingpage.auth.on_social_login"

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

