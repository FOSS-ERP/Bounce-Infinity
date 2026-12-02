"""Native XLSX styling for the standard ERPNext Trial Balance export."""

from __future__ import annotations

import json
from io import BytesIO
from typing import Any

import frappe
import xlsxwriter
from frappe import _
from frappe.desk import query_report
from frappe.desk.reportview import clean_params, parse_json
from frappe.utils import cint, cstr, sbool
from frappe.utils.xlsxutils import XLSXMetadata, XLSXStyleBuilder

TRIAL_BALANCE_REPORT = "Trial Balance"


@frappe.whitelist(methods=["POST"])
def export_query():
	"""Export Trial Balance with native XLSX styles; delegate all other reports."""
	from frappe.desk.utils import pop_csv_params

	form_params = frappe._dict(frappe.local.form_dict)
	if form_params.report_name != TRIAL_BALANCE_REPORT or form_params.file_format_type != "Excel":
		return query_report.export_query()

	csv_params = pop_csv_params(form_params)
	clean_params(form_params)
	parse_json(form_params)

	frappe.permissions.can_export(
		frappe.get_cached_value("Report", form_params.report_name, "ref_doctype"),
		raise_exception=True,
	)

	if cint(form_params.export_in_background):
		user_email = frappe.get_cached_value("User", frappe.session.user, "email")
		frappe.enqueue(
			"bounce.trial_balance_xlsx.run_export_query_job",
			user_email=user_email,
			form_params=form_params,
			csv_params=csv_params,
			queue="long",
			now=frappe.flags.in_test,
		)
		frappe.msgprint(
			_(
				"Your report is being generated in the background. You will receive an email on {0} with a download link once it is ready."
			).format(user_email)
		)
		return

	return _export_trial_balance(form_params, csv_params)


def run_export_query_job(user_email: str, form_params: frappe._dict, csv_params: dict[str, Any]):
	"""Generate a background Trial Balance export using the same standard report data."""
	from frappe.desk.utils import send_report_email

	report_name, file_extension, content = _export_trial_balance(
		form_params, csv_params, populate_response=False
	)
	send_report_email(
		user_email, report_name, file_extension, content, attached_to_name=form_params.report_name
	)


def _export_trial_balance(
	form_params: frappe._dict, csv_params: dict[str, Any], populate_response: bool = True
):
	"""Mirror Frappe's Query Report exporter and replace only XLSX presentation."""
	from frappe.desk.utils import provide_binary_file

	report_name = form_params.report_name
	file_format_type = form_params.file_format_type
	custom_columns = frappe.parse_json(form_params.custom_columns or "[]")
	# Trial Balance is hierarchical. Keep ledger accounts indented in Excel even
	# when the generic export dialog's optional indentation switch is not set.
	include_indentation = True
	include_filters = cint(form_params.include_filters)
	visible_idx = form_params.visible_idx or []
	ignore_visible_idx = sbool(form_params.get("ignore_visible_idx"))
	include_hidden_columns = cint(form_params.include_hidden_columns)

	if isinstance(visible_idx, str):
		visible_idx = json.loads(visible_idx)

	data = frappe._dict(
		query_report.run(
			report_name,
			form_params.filters,
			custom_columns=custom_columns,
			are_default_filters=False,
		)
	)
	data.report_name = report_name
	data.filters = form_params.filters
	data.applied_filters = form_params.applied_filters

	if not data.columns:
		frappe.respond_as_web_page(
			_("No data to export"), _("You can try changing the filters of your report.")
		)
		return

	if visible_idx and not ignore_visible_idx:
		filtered_result = [data.result[idx] for idx in visible_idx if 0 <= idx < len(data.result)]
		if cint(data.get("add_total_row")):
			filtered_result = query_report.add_total_row(filtered_result, data.columns)
		data.result = filtered_result

	query_report.format_fields(data, file_format_type)
	xlsx_data, column_widths, _styles = query_report.build_xlsx_data(
		data,
		include_indentation=include_indentation,
		include_filters=include_filters,
		include_hidden_columns=include_hidden_columns,
		build_styles=True,
	)
	styles = get_xlsx_styles(
		data,
		include_filters=include_filters,
		include_hidden_columns=include_hidden_columns,
		include_indentation=include_indentation,
	)

	file_extension = "xlsx"
	metadata = _build_metadata(
		data,
		include_filters=cint(include_filters),
		include_hidden_columns=cint(include_hidden_columns),
		include_indentation=True,
	)
	content = _make_workbook(xlsx_data, report_name, column_widths, styles, metadata)

	if include_filters:
		for value in (data.filters or {}).values():
			suffix = ""
			if isinstance(value, list):
				suffix = "_" + ",".join(value)
			elif isinstance(value, str) and value not in {"Yes", "No"}:
				suffix = f"_{value}"

			if query_report.valid_report_name(report_name, suffix):
				report_name += suffix

	if not populate_response:
		return report_name, file_extension, content

	provide_binary_file(_(report_name), file_extension, content)


def _make_workbook(data, report_name, column_widths, styles, metadata):
	"""Write styled rows and Excel outlines while retaining Frappe's cell formats."""
	from frappe.utils.xlsxutils import make_xlsx

	output = BytesIO()
	workbook = xlsxwriter.Workbook(output, {"in_memory": True})
	make_xlsx(data, report_name, wb=workbook, column_widths=column_widths, styles=styles)
	sheet = workbook.worksheets()[0]
	sheet.outline_settings(visible=True, symbols_below=False)
	for row_index, row in metadata.row_map.items():
		if not isinstance(row, dict) or not row.get("account") or _is_total_row(row):
			continue
		level = min(max(cint(row.get("indent")), 0), 7)
		style_ids = styles["row_styles"].get(row_index, [])
		properties = {}
		for style_id in style_ids:
			properties.update(styles["styles"][style_id])
		row_format = workbook.add_format(properties) if properties else None
		sheet.set_row(row_index, None, row_format, {"level": level})
	workbook.close()
	return output.getvalue()


def get_xlsx_styles(
	data: frappe._dict,
	*,
	include_filters: bool = False,
	include_hidden_columns: bool = False,
	include_indentation: bool = False,
) -> dict:
	"""Build Trial Balance styles from Frappe's XLSX metadata contract."""
	metadata = _build_metadata(
		data,
		include_filters=cint(include_filters),
		include_hidden_columns=cint(include_hidden_columns),
		include_indentation=cint(include_indentation),
	)
	builder = XLSXStyleBuilder(metadata)

	header_style = builder.register_style(
		{
			"bold": True,
			"bg_color": "#4472C4",
			"font_color": "#FFFFFF",
			"border": 1,
			"border_color": "#2F5597",
		}
	)
	parent_style = builder.register_style(
		{
			"bold": True,
			"bg_color": "#595959",
			"font_color": "#FFFFFF",
			"border": 1,
			"border_color": "#404040",
		}
	)
	child_group_style = builder.register_style(
		{
			"bold": True,
			"bg_color": "#D9E1F2",
			"font_color": "#1F1F1F",
			"border": 1,
			"border_color": "#A6A6A6",
		}
	)
	ledger_style = builder.register_style(
		{
			"font_color": "#333333",
			"border": 1,
			"border_color": "#D9D9D9",
		}
	)
	total_style = builder.register_style(
		{
			"bold": True,
			"bg_color": "#B4C7E7",
			"font_color": "#1F1F1F",
			"border": 1,
			"border_color": "#5B9BD5",
		}
	)

	builder.style_row(builder.header_index, header_style)
	for row_idx, row in metadata.row_map.items():
		if not isinstance(row, dict):
			continue

		if _is_total_row(row):
			builder.style_row(row_idx, total_style)
		elif row.get("is_group_account"):
			builder.style_row(row_idx, parent_style if not cint(row.get("indent")) else child_group_style)
		else:
			builder.style_row(row_idx, ledger_style)

	return builder.result


def _build_metadata(
	data: frappe._dict,
	*,
	include_filters: bool,
	include_hidden_columns: bool,
	include_indentation: bool,
) -> XLSXMetadata:
	"""Match Query Report's internal XLSX metadata so standard data stays intact."""
	columns = [column for column in data.columns if include_hidden_columns or not column.get("hidden")]
	applied_filters = data.applied_filters or {}
	filter_rows = []
	if include_filters:
		filter_rows = [
			[filter_name, query_report.format_filter_value(filter_value)]
			for filter_name, filter_value in applied_filters.items()
			if filter_value
		]

	header_index = len(filter_rows) + 1 if filter_rows else 0
	return XLSXMetadata(
		column_map=dict(enumerate(columns)),
		row_map=dict(enumerate(data.result, start=header_index + 1)),
		applied_filters_map=dict(enumerate(filter_rows)),
		has_total_row=bool(data.get("add_total_row")),
		has_indentation=bool(include_indentation),
		report_name=TRIAL_BALANCE_REPORT,
		filters=data.filters or {},
	)


def _is_total_row(row: dict[str, Any]) -> bool:
	account = cstr(row.get("account") or row.get("account_name")).strip("'")
	return account in {_("Total"), _("Grand Total")}
