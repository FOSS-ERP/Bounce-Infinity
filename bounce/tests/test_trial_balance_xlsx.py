import frappe
from frappe.tests import UnitTestCase

from bounce.trial_balance_xlsx import get_xlsx_styles


class TestTrialBalanceXlsx(UnitTestCase):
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
