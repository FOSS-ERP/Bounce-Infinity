// Copyright (c) 2026, pavithra@fosserp.com and contributors
// For license information, please see license.txt

// GATE ENTRY AUTOMATION
//
// MODES
// 1. purchase_order1 = Purchase Order
// 2. purchase_return = Purchase Return / Purchase Receipt
// 3. invoicechallan  = Sales Invoice / Challan
//
// SOURCE FIELDS
// purchase_order
// purchase_receipt
// sales_invoice
//
// CHILD TABLE
// item = Gate Pass Item Table
//
// qty           = Source Qty
// gate_pass_qty = Actual Gate Qty
// rate          = Source Rate
// amount        = gate_pass_qty × rate


frappe.ui.form.on("Gate Entry", {
	setup(frm) {
		frm.set_query("vendor_address", function () {
			if (!frm.doc.vendor) {
				return {
					filters: {
						name: "",
					},
				};
			}

			return {
				query: "frappe.contacts.doctype.address.address.address_query",
				filters: {
					link_doctype: "Supplier",
					link_name: frm.doc.vendor,
				},
			};
		});

		frm.set_query("purchase_order", function () {
			if (frm.doc.purchase_order1 != 1) {
				return {
					filters: {
						name: "",
					},
				};
			}

			let filters = {
				docstatus: 1,
			};

			if (frm.doc.vendor) {
				filters.supplier = frm.doc.vendor;
			}

			return {
				filters: filters,
			};
		});

		frm.set_query("purchase_receipt", function () {
			if (frm.doc.purchase_return != 1) {
				return {
					filters: {
						name: "",
					},
				};
			}

			let filters = {
				docstatus: 1,
				is_return: 1,
			};

			if (frm.doc.vendor) {
				filters.supplier = frm.doc.vendor;
			}

			return {
				filters: filters,
			};
		});

		frm.set_query("sales_invoice", function () {
			if (frm.doc.invoicechallan != 1) {
				return {
					filters: {
						name: "",
					},
				};
			}

			return {
				filters: {
					docstatus: 1,
				},
			};
		});
	},

	refresh(frm) {
        set_gate_item_permissions(frm);

        if (frm.doc.vendor_address) {
            render_vendor_address(frm);
        } else {
            clear_vendor_address_html(frm);
        }

        setTimeout(function () {
            refresh_enter_buttons(frm);
        }, 150);

        if (
            frm.doc.purchase_order1 == 1 &&
            !frm.is_new() &&
            frm.doc.purchase_order &&
            (frm.doc.item || []).length &&
            frm.doc.receipt_status !== "Fully Received"      // <-- ADDED
        ) {
            frm.add_custom_button(
                __("Purchase Receipt"),
                function () {
                    create_purchase_receipt(frm);
                },
                __("Create")
            );
        }

        // OPTIONAL: status indicator in the form header
        if (!frm.is_new() && frm.doc.purchase_order1) {
            const status = frm.doc.receipt_status || "Pending";
            const colors = {
                "Pending": "orange",
                "Partially Received": "yellow",
                "Fully Received": "green",
            };
            frm.page.set_indicator(__(status), colors[status]);
        }
    },

	before_save(frm) {
		set_gate_entry_naming_series(frm);
	},

	validate(frm) {
		(frm.doc.item || []).forEach(function (row) {
			const source_qty = flt(row.qty);
			const gate_qty = flt(row.gate_pass_qty);

			if (gate_qty < 0) {
				frappe.throw(
					`Row ${row.idx}: Gate Pass Qty cannot be negative
                    for item <b>${row.item_code}</b>.`
				);
			}

			if (gate_qty > source_qty) {
				frappe.throw(
					`Row ${row.idx}: Gate Pass Qty
                    <b>${gate_qty}</b>
                    cannot be greater than Source Qty
                    <b>${source_qty}</b>
                    for item <b>${row.item_code}</b>.`
				);
			}

			if (
				frm.doc.purchase_order1 == 1 &&
				frm.doc.purchase_order &&
				!row.purchase_order_item
			) {
				frappe.throw(
					`Row ${row.idx}: Purchase Order Item reference is missing
                    for <b>${row.item_code}</b>.<br><br>
                    Please click <b>Enter</b> again.`
				);
			}
		});
	},

	vendor(frm) {
		frm.set_value("vendor_address", "");

		if (frm.fields_dict.purchase_order) {
			frm.set_value("purchase_order", "");
		}

		if (frm.fields_dict.purchase_receipt) {
			frm.set_value("purchase_receipt", "");
		}

		if (frm.fields_dict.sales_invoice) {
			frm.set_value("sales_invoice", "");
		}

		frm.clear_table("item");
		frm.refresh_field("item");

		clear_vendor_address_html(frm);

		setTimeout(function () {
			refresh_enter_buttons(frm);
		}, 150);
	},

	purchase_order1(frm) {
		set_gate_entry_naming_series(frm);

		setTimeout(function () {
			refresh_enter_buttons(frm);
		}, 200);
	},

	purchase_return(frm) {
		set_gate_entry_naming_series(frm);

		setTimeout(function () {
			refresh_enter_buttons(frm);
		}, 200);
	},

	invoicechallan(frm) {
		set_gate_entry_naming_series(frm);

		setTimeout(function () {
			refresh_enter_buttons(frm);
		}, 200);
	},

	vendor_address(frm) {
		render_vendor_address(frm);
	},

	purchase_order(frm) {
		setTimeout(function () {
			refresh_enter_buttons(frm);
		}, 100);
	},

	purchase_receipt(frm) {
		setTimeout(function () {
			refresh_enter_buttons(frm);
		}, 100);
	},

	sales_invoice(frm) {
		setTimeout(function () {
			refresh_enter_buttons(frm);
		}, 100);
	},
});

function set_gate_item_permissions(frm) {
	if (!frm.fields_dict.item || !frm.fields_dict.item.grid) {
		return;
	}

	const grid = frm.fields_dict.item.grid;

	// Source Qty
	grid.update_docfield_property("qty", "read_only", 1);

	// Gate Pass Qty
	grid.update_docfield_property("gate_pass_qty", "read_only", 0);

	// Rate
	grid.update_docfield_property("rate", "read_only", 1);

	// Amount
	grid.update_docfield_property("amount", "read_only", 1);

	// Purchase Order
	grid.update_docfield_property("purchase_order", "read_only", 1);

	// Purchase Order Item
	grid.update_docfield_property("purchase_order_item", "read_only", 1);

	frm.refresh_field("item");
}

frappe.ui.form.on("Gate Pass Item Table", {
	gate_pass_qty(frm, cdt, cdn) {
		validate_and_calculate_gate_qty(frm, cdt, cdn);
	},

	rate(frm, cdt, cdn) {
		validate_and_calculate_gate_qty(frm, cdt, cdn);
	},
});

function validate_and_calculate_gate_qty(frm, cdt, cdn) {
	const row = locals[cdt][cdn];

	const source_qty = flt(row.qty);
	const gate_qty = flt(row.gate_pass_qty);
	const rate = flt(row.rate);

	if (gate_qty < 0) {
		frappe.model.set_value(cdt, cdn, "gate_pass_qty", 0);
		frappe.model.set_value(cdt, cdn, "amount", 0);

		frappe.msgprint({
			title: "Invalid Gate Pass Qty",
			message: "Gate Pass Qty cannot be negative.",
			indicator: "red",
		});

		return;
	}

	if (gate_qty > source_qty) {
		frappe.model.set_value(cdt, cdn, "gate_pass_qty", source_qty);
		frappe.model.set_value(cdt, cdn, "amount", source_qty * rate);

		frappe.msgprint({
			title: "Gate Pass Qty Exceeds Source Qty",
			message: `Gate Pass Qty cannot be greater than Source Qty.
                <br><br>
                <b>Item:</b> ${row.item_code}
                <br>
                <b>Source Qty:</b> ${source_qty}
                <br>
                <b>Entered Qty:</b> ${gate_qty}`,
			indicator: "red",
		});

		return;
	}

	frappe.model.set_value(cdt, cdn, "amount", gate_qty * rate);
}

function refresh_enter_buttons(frm) {
	["purchase_order", "purchase_receipt", "sales_invoice"].forEach(function (fieldname) {
		const field = frm.fields_dict[fieldname];

		if (field && field.$wrapper) {
			field.$wrapper.find(".gate-entry-enter-btn").remove();
		}
	});

	if (frm.doc.purchase_order1 == 1) {
		add_enter_button(frm, "purchase_order", function () {
			if (!frm.doc.purchase_order) {
				frappe.msgprint("Please select a Purchase Order first.");

				return;
			}

			fetch_purchase_order(frm);
		});

		return;
	}

	if (frm.doc.purchase_return == 1) {
		add_enter_button(frm, "purchase_receipt", function () {
			if (!frm.doc.purchase_receipt) {
				frappe.msgprint("Please select a Purchase Receipt first.");

				return;
			}

			fetch_purchase_receipt(frm);
		});

		return;
	}

	if (frm.doc.invoicechallan == 1) {
		add_enter_button(frm, "sales_invoice", function () {
			if (!frm.doc.sales_invoice) {
				frappe.msgprint("Please select a Sales Invoice first.");

				return;
			}

			fetch_sales_invoice(frm);
		});
	}
}

function add_enter_button(frm, fieldname, callback) {
	const field = frm.fields_dict[fieldname];

	if (!field || !field.$wrapper) {
		console.warn("Gate Entry source field not found:", fieldname);

		return;
	}

	// Remove duplicate
	field.$wrapper.find(".gate-entry-enter-btn").remove();

	const input_area = field.$wrapper.find(".control-input");

	if (!input_area.length) {
		console.warn("Control input not found for:", fieldname);

		return;
	}

	input_area.css({
		display: "flex",
		"align-items": "center",
		gap: "8px",
	});

	input_area.find(".link-field").css({
		flex: "1",
		"min-width": "0",
	});

	const button = $(`
        <button
            type="button"
            class="btn btn-sm btn-primary gate-entry-enter-btn"
            style="
                flex: 0 0 auto;
                white-space: nowrap;
            "
        >
            Enter
        </button>
    `);

	button.on("click", function (e) {
		e.preventDefault();
		e.stopPropagation();

		callback();
	});

	input_area.append(button);
}

async function fetch_purchase_order(frm) {
	if (frm.doc.purchase_order1 != 1) {
		frappe.msgprint("Please select Purchase Order mode first.");

		return;
	}

	if (!frm.doc.purchase_order) {
		frappe.msgprint("Please select a Purchase Order.");

		return;
	}

	frappe.dom.freeze("Fetching Purchase Order...");

	try {
		const po = await frappe.db.get_doc("Purchase Order", frm.doc.purchase_order);

		if (frm.doc.vendor && po.supplier !== frm.doc.vendor) {
			frappe.throw(
				`Purchase Order ${po.name}
                belongs to supplier
                <b>${po.supplier}</b>,
                not <b>${frm.doc.vendor}</b>.`
			);
		}

		frm.clear_table("item");

		(po.items || []).forEach(function (po_item) {
			let row = frm.add_child("item");

			row.item_code = po_item.item_code;
			row.item_name = po_item.item_name;

			if ("description" in row) {
				row.description = po_item.description;
			}

			// PO Qty
			row.qty = flt(po_item.qty);

			// Actual Gate Qty
			row.gate_pass_qty = 0;

			row.uom = po_item.uom;

			if ("stock_uom" in row) {
				row.stock_uom = po_item.stock_uom;
			}

			if ("conversion_factor" in row) {
				row.conversion_factor = flt(po_item.conversion_factor) || 1;
			}

			row.rate = flt(po_item.rate);

			row.amount = 0;

			row.purchase_order = po.name;
			row.purchase_order_item = po_item.name;

			if ("price_list_rate" in row) {
				row.price_list_rate = po_item.price_list_rate;
			}

			if ("discount_percentage" in row) {
				row.discount_percentage = po_item.discount_percentage;
			}

			if ("discount_amount" in row) {
				row.discount_amount = po_item.discount_amount;
			}

			if ("warehouse" in row) {
				row.warehouse = "Bhiwadi - Quality - BE1PL";
			}

			if ("schedule_date" in row) {
				row.schedule_date = po_item.schedule_date;
			}

			if ("received_qty" in row) {
				row.received_qty = po_item.received_qty || 0;
			}

			if ("billed_amt" in row) {
				row.billed_amt = po_item.billed_amt || 0;
			}

			if ("gst_hsn_code" in row) {
				row.gst_hsn_code = po_item.gst_hsn_code;
			}
		});

		frm.refresh_field("item");

		set_gate_item_permissions(frm);

		frappe.show_alert({
			message: `${po.items.length} item(s) fetched from ${po.name}`,
			indicator: "green",
		});
	} catch (error) {
		console.error(error);

		frappe.msgprint({
			title: "Unable to Fetch Purchase Order",
			message: error.message || "Unable to fetch Purchase Order.",
			indicator: "red",
		});
	} finally {
		frappe.dom.unfreeze();
	}
}

async function fetch_purchase_receipt(frm) {
	if (frm.doc.purchase_return != 1) {
		frappe.msgprint("Please select Purchase Return mode first.");

		return;
	}

	if (!frm.doc.purchase_receipt) {
		frappe.msgprint("Please select a Purchase Receipt.");

		return;
	}

	frappe.dom.freeze("Fetching Purchase Receipt...");

	try {
		const pr = await frappe.db.get_doc("Purchase Receipt", frm.doc.purchase_receipt);

		if (frm.doc.vendor && pr.supplier !== frm.doc.vendor) {
			frappe.throw(
				`Purchase Receipt ${pr.name}
                belongs to supplier
                <b>${pr.supplier}</b>,
                not <b>${frm.doc.vendor}</b>.`
			);
		}

		frm.clear_table("item");

		(pr.items || []).forEach(function (pr_item) {
			let row = frm.add_child("item");

			row.item_code = pr_item.item_code;
			row.item_name = pr_item.item_name;

			if ("description" in row) {
				row.description = pr_item.description;
			}

			// Source PR Qty
			row.qty = Math.abs(flt(pr_item.qty));

			// Actual Gate Qty
			row.gate_pass_qty = 0;

			row.uom = pr_item.uom;

			if ("stock_uom" in row) {
				row.stock_uom = pr_item.stock_uom;
			}

			if ("conversion_factor" in row) {
				row.conversion_factor = flt(pr_item.conversion_factor) || 1;
			}

			row.rate = Math.abs(flt(pr_item.rate));

			row.amount = 0;

			if ("purchase_receipt" in row) {
				row.purchase_receipt = pr.name;
			}

			if ("purchase_receipt_item" in row) {
				row.purchase_receipt_item = pr_item.name;
			}

			if ("warehouse" in row) {
				row.warehouse = pr_item.warehouse;
			}

			if ("gst_hsn_code" in row) {
				row.gst_hsn_code = pr_item.gst_hsn_code;
			}
		});

		frm.refresh_field("item");

		set_gate_item_permissions(frm);

		frappe.show_alert({
			message: `${pr.items.length} item(s) fetched from ${pr.name}`,
			indicator: "green",
		});
	} catch (error) {
		console.error(error);

		frappe.msgprint({
			title: "Unable to Fetch Purchase Receipt",
			message: error.message || "Unable to fetch Purchase Receipt.",
			indicator: "red",
		});
	} finally {
		frappe.dom.unfreeze();
	}
}

async function fetch_sales_invoice(frm) {
	if (frm.doc.invoicechallan != 1) {
		frappe.msgprint("Please select Invoice / Challan mode first.");

		return;
	}

	if (!frm.doc.sales_invoice) {
		frappe.msgprint("Please select a Sales Invoice.");

		return;
	}

	frappe.dom.freeze("Fetching Sales Invoice...");

	try {
		const si = await frappe.db.get_doc("Sales Invoice", frm.doc.sales_invoice);

		frm.clear_table("item");

		(si.items || []).forEach(function (si_item) {
			let row = frm.add_child("item");

			row.item_code = si_item.item_code;
			row.item_name = si_item.item_name;

			if ("description" in row) {
				row.description = si_item.description;
			}

			// Source Invoice Qty
			row.qty = Math.abs(flt(si_item.qty));

			// Actual Gate Qty
			row.gate_pass_qty = 0;

			row.uom = si_item.uom;

			if ("stock_uom" in row) {
				row.stock_uom = si_item.stock_uom;
			}

			if ("conversion_factor" in row) {
				row.conversion_factor = flt(si_item.conversion_factor) || 1;
			}

			row.rate = Math.abs(flt(si_item.rate));

			row.amount = 0;

			if ("sales_invoice" in row) {
				row.sales_invoice = si.name;
			}

			if ("sales_invoice_item" in row) {
				row.sales_invoice_item = si_item.name;
			}

			if ("warehouse" in row) {
				row.warehouse = si_item.warehouse;
			}

			if ("gst_hsn_code" in row) {
				row.gst_hsn_code = si_item.gst_hsn_code;
			}
		});

		frm.refresh_field("item");

		set_gate_item_permissions(frm);

		frappe.show_alert({
			message: `${si.items.length} item(s) fetched from ${si.name}`,
			indicator: "green",
		});
	} catch (error) {
		console.error(error);

		frappe.msgprint({
			title: "Unable to Fetch Sales Invoice",
			message: error.message || "Unable to fetch Sales Invoice.",
			indicator: "red",
		});
	} finally {
		frappe.dom.unfreeze();
	}
}

function render_vendor_address(frm) {
	if (!frm.doc.vendor_address) {
		clear_vendor_address_html(frm);

		return;
	}

	frappe.db
		.get_doc("Address", frm.doc.vendor_address)
		.then(function (address) {
			let address_parts = [];

			if (address.address_line1) {
				address_parts.push(frappe.utils.escape_html(address.address_line1));
			}

			if (address.address_line2) {
				address_parts.push(frappe.utils.escape_html(address.address_line2));
			}

			let location = [];

			if (address.city) {
				location.push(frappe.utils.escape_html(address.city));
			}

			if (address.state) {
				location.push(frappe.utils.escape_html(address.state));
			}

			if (address.pincode) {
				location.push(frappe.utils.escape_html(address.pincode));
			}

			if (location.length) {
				address_parts.push(location.join(", "));
			}

			if (address.country) {
				address_parts.push(frappe.utils.escape_html(address.country));
			}

			let html = `
            <div style="
                padding: 12px 15px;
                border: 1px solid var(--border-color);
                border-radius: 6px;
                background: var(--control-bg);
            ">

                <div style="
                    font-weight: 600;
                    margin-bottom: 6px;
                ">
                    ${frappe.utils.escape_html(address.address_title || "")}
                </div>

                <div>
                    ${address_parts.join("<br>")}
                </div>
        `;

			if (address.phone) {
				html += `
                <div style="margin-top:6px;">
                    <b>Phone:</b>
                    ${frappe.utils.escape_html(address.phone)}
                </div>
            `;
			}

			if (address.email_id) {
				html += `
                <div>
                    <b>Email:</b>
                    ${frappe.utils.escape_html(address.email_id)}
                </div>
            `;
			}

			if (address.gstin) {
				html += `
                <div>
                    <b>GSTIN:</b>
                    ${frappe.utils.escape_html(address.gstin)}
                </div>
            `;
			}

			html += `</div>`;

			if (frm.fields_dict.html_onyd) {
				frm.fields_dict.html_onyd.$wrapper.html(html);
			}
		})
		.catch(function (error) {
			console.error("Unable to load vendor address:", error);

			clear_vendor_address_html(frm);
		});
}

function clear_vendor_address_html(frm) {
	if (frm.fields_dict.html_onyd) {
		frm.fields_dict.html_onyd.$wrapper.empty();
	}
}

function create_purchase_receipt(frm) {
	if (frm.is_dirty()) {
		frappe.msgprint({
			title: "Save Gate Entry",
			message: "Please save the Gate Entry before creating the Purchase Receipt.",
			indicator: "orange",
		});
		return;
	}

	frappe.confirm("Create Purchase Receipt from the Gate Entry quantities?", function () {
		frappe.call({
			method: "bounce.bounce_infinity.doctype.gate_entry.gate_entry.create_purchase_receipt",
			args: { gate_entry: frm.doc.name },
			freeze: true,
			freeze_message: __("Creating Purchase Receipt..."),
			callback: function (r) {
				if (r.message) {
					frappe.show_alert({
						message: `Purchase Receipt ${r.message} created`,
						indicator: "green",
					});
					frappe.set_route("Form", "Purchase Receipt", r.message);
				}
			},
		});
	});
}

function set_gate_entry_naming_series(frm) {
	// Only apply before first save
	if (!frm.is_new()) {
		return;
	}

	// Purchase Order
	// Example: 2601000001
	if (frm.doc.purchase_order1 == 1) {
		frm.set_value("naming_series", "2601.######");

		return;
	}

	// Purchase Return
	// Example: 2631000001
	if (frm.doc.purchase_return == 1) {
		frm.set_value("naming_series", "2631.######");

		return;
	}

	// Invoice / Challan
	// Example: 2620000001
	if (frm.doc.invoicechallan == 1) {
		frm.set_value("naming_series", "262.#######");

		return;
	}
}
