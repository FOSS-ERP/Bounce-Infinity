// Add a direct styled XLSX export to the standard Trial Balance report.
(() => {
	function add_export_button() {
		const report = frappe.query_report;
		if (!report || report.report_name !== "Trial Balance" || !report.page) return;
		const route = frappe.get_route();
		if (route[0] !== "query-report" || route[1] !== "Trial Balance") return;
		if (report.page.wrapper.find(".bounce-trial-balance-export").length) return;

		const button = report.page.add_inner_button(__("Export Styled Excel"), () => {
			const filters = report.get_filter_values(true);
			if (!filters) return;
			open_url_post(frappe.request.url, {
				cmd: "bounce.trial_balance_xlsx.export_query",
				report_name: "Trial Balance",
				file_format_type: "Excel",
				filters,
				applied_filters: report.get_applied_filters(filters),
				custom_columns: report.custom_columns || [],
				ignore_visible_idx: 1,
				include_indentation: 1,
				include_filters: 0,
				include_hidden_columns: 0,
				export_in_background: 0,
			});
		});
		button.addClass("bounce-trial-balance-export");
	}

	$(document).ready(() => {
		new MutationObserver(add_export_button).observe(document.body, {
			childList: true,
			subtree: true,
		});
		frappe.router.on("change", add_export_button);
		add_export_button();
	});
})();
