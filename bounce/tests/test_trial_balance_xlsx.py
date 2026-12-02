from io import BytesIO
from unittest.mock import patch
from xml.etree import ElementTree
from zipfile import ZipFile

import frappe
from frappe.tests import UnitTestCase

from bounce.trial_balance_xlsx import _build_metadata, _export_trial_balance, _make_workbook, get_xlsx_styles


class TestTrialBalanceXlsx(UnitTestCase):
	def test_export_preserves_report_values_and_styles(self):
		data = frappe._dict(
			columns=[
				{"fieldname": "account", "fieldtype": "Data", "label": "Account", "width": 300},
				{"fieldname": "debit", "fieldtype": "Float", "label": "Debit", "width": 150},
			],
			result=[{"account": "Assets", "is_group_account": 1, "indent": 0, "debit": 100}],
			add_total_row=0,
		)
		params = frappe._dict(
			report_name="Trial Balance",
			file_format_type="Excel",
			filters={},
			applied_filters={},
			custom_columns=[],
			include_filters=0,
			include_hidden_columns=0,
			visible_idx=[],
			ignore_visible_idx=1,
		)
		with patch("bounce.trial_balance_xlsx.query_report.run", return_value=data):
			_name, extension, content = _export_trial_balance(params, {}, populate_response=False)
		self.assertEqual(extension, "xlsx")
		with ZipFile(BytesIO(content)) as workbook:
			sheet = workbook.read("xl/worksheets/sheet1.xml")
			self.assertIn(b"FF595959", workbook.read("xl/styles.xml"))
			self.assertIn(b"<v>100</v>", sheet)

	def test_generated_workbook_has_styles_and_outline(self):
		data = frappe._dict(
			columns=[
				{"fieldname": "account", "fieldtype": "Data"},
				{"fieldname": "debit", "fieldtype": "Float"},
			],
			result=[
				{"account": "Assets", "indent": 0, "is_group_account": 1, "debit": 100},
				{"account": "Current Assets", "indent": 1, "is_group_account": 1, "debit": 100},
				{"account": "Bank", "indent": 2, "is_group_account": 0, "debit": 100},
				{"account": "Total", "debit": 100},
			],
			filters={},
			applied_filters={},
			add_total_row=0,
		)
		styles = get_xlsx_styles(data, include_indentation=True)
		metadata = _build_metadata(
			data, include_filters=False, include_hidden_columns=False, include_indentation=True
		)
		content = _make_workbook(
			[["Account", "Debit"], ["Assets", 100], ["Current Assets", 100], ["Bank", 100], ["Total", 100]],
			"Trial Balance",
			[35, 18],
			styles,
			metadata,
		)
		with ZipFile(BytesIO(content)) as book:
			sheet = ElementTree.fromstring(book.read("xl/worksheets/sheet1.xml"))
			styles_xml = book.read("xl/styles.xml")
		ns = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
		rows = {int(row.attrib["r"]): row for row in sheet.findall(".//x:row", ns)}
		self.assertEqual(rows[3].get("outlineLevel"), "1")
		self.assertEqual(rows[4].get("outlineLevel"), "2")
		self.assertIn(b"FF595959", styles_xml)
		self.assertIn(b"FFD9E1F2", styles_xml)
		self.assertEqual(rows[4].find("x:c[@r='B4']/x:v", ns).text, "100")

	def test_styles_accounts_by_hierarchy_and_total(self):
		data = frappe._dict(
			columns=[
				{"fieldname": "account", "fieldtype": "Link", "width": 300},
				{"fieldname": "debit", "fieldtype": "Currency", "width": 150},
			],
			result=[
				frappe._dict(account="Assets", is_group_account=1, indent=0),
				frappe._dict(account="Current Assets", is_group_account=1, indent=1),
				frappe._dict(account="Bank", is_group_account=0, indent=2, debit=100),
				frappe._dict(account="'Total'", is_group_account=0, indent=0, debit=100),
			],
			filters={},
			applied_filters={},
			add_total_row=0,
		)

		styles = get_xlsx_styles(data, include_indentation=True)
		row_styles = styles["row_styles"]
		style_definitions = styles["styles"]

		self.assertEqual(style_definitions[row_styles[0][-1]]["bg_color"], "#4472C4")
		self.assertEqual(style_definitions[row_styles[1][-1]]["bg_color"], "#595959")
		self.assertEqual(style_definitions[row_styles[2][-1]]["bg_color"], "#D9E1F2")
		self.assertEqual(style_definitions[row_styles[3][-1]]["font_color"], "#333333")
		self.assertEqual(style_definitions[row_styles[4][-1]]["bg_color"], "#B4C7E7")

	def test_styles_position_header_after_filters(self):
		data = frappe._dict(
			columns=[{"fieldname": "account", "fieldtype": "Link", "width": 300}],
			result=[frappe._dict(account="Assets", is_group_account=1, indent=0)],
			filters={"company": "Test Company"},
			applied_filters={"Company": "Test Company"},
			add_total_row=0,
		)

		styles = get_xlsx_styles(data, include_filters=True)
		header_style = styles["styles"][styles["row_styles"][2][-1]]
		self.assertEqual(header_style["bg_color"], "#4472C4")
