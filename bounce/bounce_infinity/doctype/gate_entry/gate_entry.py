# Copyright (c) 2026, pavithra@fosserp.com and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, nowdate, nowtime
from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt

QUALITY_WAREHOUSE = "Bhiwadi - Quality - BE1PL"


class GateEntry(Document):
	pass


def get_received_map(gate_entry):
	"""Qty already covered by non-cancelled Purchase Receipts, per PO line."""
	rows = frappe.db.sql(
		"""
		SELECT pri.purchase_order_item, SUM(pri.received_qty) AS qty
		FROM `tabPurchase Receipt Item` pri
		JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
		WHERE pr.docstatus < 2 AND pr.is_return = 0 AND pr.gate_entry = %s
		GROUP BY pri.purchase_order_item
		""",
		gate_entry,
		as_dict=True,
	)
	return {r.purchase_order_item: flt(r.qty) for r in rows}


@frappe.whitelist()
def create_purchase_receipt(gate_entry):
	# Row lock: a double click waits here instead of creating two receipts
	frappe.db.get_value("Gate Entry", gate_entry, "name", for_update=True)

	ge = frappe.get_doc("Gate Entry", gate_entry)
	ge.check_permission("read")
	frappe.has_permission("Purchase Receipt", "create", throw=True)

	if not ge.purchase_order1:
		frappe.throw(_("Purchase Receipt can only be created in Purchase Order mode."))
	if not ge.purchase_order:
		frappe.throw(_("Please select a Purchase Order first."))

	po = frappe.get_doc("Purchase Order", ge.purchase_order)
	if po.docstatus != 1:
		frappe.throw(_("Purchase Order {0} is not submitted.").format(po.name))
	if ge.vendor and po.supplier != ge.vendor:
		frappe.throw(
			_("Purchase Order {0} belongs to {1}, not {2}.").format(po.name, po.supplier, ge.vendor)
		)

	received = get_received_map(ge.name)
	remaining = {}

	for row in ge.get("item") or []:
		gate_qty = flt(row.gate_pass_qty)
		if gate_qty <= 0:
			continue
		if gate_qty > flt(row.qty):
			frappe.throw(
				_("Row {0}: Gate Pass Qty {1} cannot exceed PO Qty {2} for {3}.").format(
					row.idx, gate_qty, row.qty, row.item_code
				)
			)
		if not row.purchase_order_item:
			frappe.throw(
				_("Row {0}: Purchase Order Item reference is missing for {1}.").format(
					row.idx, row.item_code
				)
			)
		remaining[row.purchase_order_item] = remaining.get(row.purchase_order_item, 0) + gate_qty

	if not remaining:
		frappe.throw(_("Please enter Gate Pass Qty for at least one item."))

	# Subtract what is already covered by earlier receipts
	for key in list(remaining):
		remaining[key] -= received.get(key, 0)
		if remaining[key] <= 0:
			del remaining[key]

	if not remaining:
		frappe.throw(_("All Gate Entry quantities already have a Purchase Receipt."))

	pr = make_purchase_receipt(po.name)
	pr.gate_entry = ge.name
	pr.posting_date = nowdate()
	pr.posting_time = nowtime()

	items = []
	for item in pr.items:
		qty = remaining.get(item.purchase_order_item)
		if not qty:
			continue
		item.qty = qty
		item.received_qty = qty
		item.warehouse = QUALITY_WAREHOUSE
		items.append(item)

	if not items:
		frappe.throw(_("No Gate Entry item is pending on Purchase Order {0}.").format(po.name))

	pr.set("items", items)
	for i, item in enumerate(pr.items, 1):
		item.idx = i

	pr.insert()  # runs with the user's permissions
	return pr.name


# ---- Receipt Status (called from hooks.py doc_events on Purchase Receipt) ----

def update_gate_entry_status(doc, method=None):
	if doc.get("gate_entry"):
		set_receipt_status(doc.gate_entry)


def set_receipt_status(gate_entry):
	ge = frappe.get_doc("Gate Entry", gate_entry)
	if not ge.purchase_order1:
		return

	expected = {}
	for row in ge.get("item") or []:
		if flt(row.gate_pass_qty) > 0:
			expected[row.purchase_order_item] = (
				expected.get(row.purchase_order_item, 0) + flt(row.gate_pass_qty)
			)

	received = get_received_map(gate_entry)

	if not any(received.values()):
		status = "Pending"
	elif expected and all(received.get(k, 0) >= q for k, q in expected.items()):
		status = "Fully Received"
	else:
		status = "Partially Received"

	frappe.db.set_value("Gate Entry", gate_entry, "receipt_status", status, update_modified=False)