app_name = "bounce"
app_title = "Bounce-Infinity"
app_publisher = "pavithra@fosserp.com"
app_description = "Bounce-Infinity"
app_email = "pavithra@fosserp.com"
app_license = "mit"

app_include_js = "/assets/bounce/js/trial_balance_export.js"

required_apps = ["erpnext"]

after_install = "bounce.install.after_install"

doctype_js = {
	"Purchase Receipt": "public/js/purchase_receipt.js",
	"Serial No": "public/js/serial_no.js",
	"Warranty Claim": "public/js/warranty_claim.js",
}

doc_events = {
	"Purchase Receipt": {
		"validate": [
			"bounce.bounce_infinity.doctype.incoming_quality_inspection.incoming_quality_inspection.clear_qc_status_for_return",
			"bounce.bounce_infinity.doctype.incoming_quality_inspection.incoming_quality_inspection.validate_qc_purchase_return",
		],
		"on_submit": [
			"bounce.supplier_warranty.populate_purchase_receipt_serials",
			"bounce.supplier_warranty.sync_purchase_return",
            "bounce.bounce_infinity.doctype.gate_entry.gate_entry.update_gate_entry_status",
		],
		"on_cancel": [
            "bounce.supplier_warranty.sync_purchase_return",
            "bounce.bounce_infinity.doctype.gate_entry.gate_entry.update_gate_entry_status",
		],
        "after_insert": "bounce.bounce_infinity.doctype.gate_entry.gate_entry.update_gate_entry_status",
        "after_delete": "bounce.bounce_infinity.doctype.gate_entry.gate_entry.update_gate_entry_status",
	},
	"Purchase Invoice": {
		"on_submit": "bounce.supplier_warranty.sync_debit_note",
		"on_cancel": "bounce.supplier_warranty.sync_debit_note",
	},
	"Serial No": {"validate": "bounce.supplier_warranty.populate_serial_purchase_origin"},
	"Warranty Claim": {"validate": "bounce.supplier_warranty.populate_warranty_claim"},
}

# Keep the standard Query Report Export menu. Only Trial Balance XLSX exports
# are routed through the custom app so they can use the v16 XLSX style API
# without modifying ERPNext's report module.
override_whitelisted_methods = {
	"frappe.desk.query_report.export_query": "bounce.trial_balance_xlsx.export_query",
}

fixtures = [
	{
		"dt": "Custom Field",
		"filters": [
			[
				"name",
				"in",
				[
					"Purchase Receipt-custom_qc_status",
					"Purchase Receipt-custom_incoming_quality_inspection",
                    "Purchase Receipt-gate_entry",
					"Purchase Receipt Item-custom_incoming_qc_allocation",
					"Stock Entry-custom_incoming_quality_inspection",
					"Stock Entry-custom_qc_result",
					"Stock Entry Detail-custom_incoming_qc_allocation",
					"Stock Entry Detail-custom_purchase_receipt",
					"Stock Entry Detail-custom_purchase_receipt_item",
					"Warehouse-custom_is_qc_accepted_warehouse",
					"Warehouse-custom_is_qc_rejected_warehouse",
				],
			]
		],
	},
	{"dt": "Report", "filters": [["name", "=", "Supplier Warranty Recovery"]]},
	{"dt": "Role", "filters": [["name", "=", "Warranty Manager"]]},
]

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "bounce",
# 		"logo": "/assets/bounce/logo.png",
# 		"title": "Bounce-Infinity",
# 		"route": "/bounce",
# 		"has_permission": "bounce.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/bounce/css/bounce.css"
# app_include_js = "/assets/bounce/js/bounce.js"

# include js, css files in header of web template
# web_include_css = "/assets/bounce/css/bounce.css"
# web_include_js = "/assets/bounce/js/bounce.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "bounce/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "bounce/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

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
# 	"methods": "bounce.utils.jinja_methods",
# 	"filters": "bounce.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "bounce.install.before_install"
# after_install = "bounce.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "bounce.uninstall.before_uninstall"
# after_uninstall = "bounce.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "bounce.utils.before_app_install"
# after_app_install = "bounce.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "bounce.utils.before_app_uninstall"
# after_app_uninstall = "bounce.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "bounce.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "bounce.notifications.get_notification_config"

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
# 		"bounce.tasks.all"
# 	],
# 	"daily": [
# 		"bounce.tasks.daily"
# 	],
# 	"hourly": [
# 		"bounce.tasks.hourly"
# 	],
# 	"weekly": [
# 		"bounce.tasks.weekly"
# 	],
# 	"monthly": [
# 		"bounce.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "bounce.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "bounce.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "bounce.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "bounce.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["bounce.utils.before_request"]
# after_request = ["bounce.utils.after_request"]

# Job Events
# ----------
# before_job = ["bounce.utils.before_job"]
# after_job = ["bounce.utils.after_job"]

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
# 	"bounce.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []
