// Client Script | DocType: Item | Name: Item MVPT View (25 Nov 2026, test)
// The MVPT design (section "MVPT Design (HT PT)") shown as labelled fields in columns, like the Control
// Transformer section, instead of grid tables. Item has no column room on test, so the values stay in the
// child tables (Item MVPT Detail / Secondary / Insulation) - edited under "MVPT values - edit" - and this
// script draws them read-only into the HTML field custom_mvpt_view.
(function () {
	const D = [
		["SPECIFICATION", [["hsv_kv", "HSV (kV)"], ["insulation_level", "IL (kVp)"], ["voltage_factor", "VF"], ["frequency_hz", "Frequency (Hz)"],
			["drawing_no", "Drg. No"], ["primary_voltage", "Primary Voltage"], ["primary_connection", "Connection (Primary)"]]],
		["SECONDARY WINDING", [["former_dia_1_mm", "Rect Former Dia (mm)"], ["former_dia_2_mm", "Rect Former Dia 2 (mm)"], ["former_length_mm", "Rect Former Length (mm)"],
			["winding_length_mm", "Winding Length (mm)"], ["sec_insulation_wt_kg", "Total KP/LP/CP/PL Wt (kg)"], ["sec_copper_wt_kg", "Total Secondary Copper Wt (kg)"],
			["sec_coil_wt_kg", "Total Secondary Coil Wt (kg)"], ["sec_coil_finished_od_mm", "Sec. Coil Finished OD (mm)"], ["sec_coil_finished_length_mm", "Sec. Coil Finished Length (mm)"]]],
		["COMPENSATION WINDING", [["comp_turns", "No. of Turns"], ["comp_swg", "Conductor (SWG)"], ["comp_area_mm2", "Area of Conductor (mm²)"],
			["comp_layers", "No of Layers"], ["comp_copper_wt_kg", "Weight of Copper (kg)"]]],
		["PRIMARY WINDING", [["pri_turns_step_1", "Pri. Turns Step-1"], ["pri_turns_step_2", "Pri. Turns Step-2"], ["pri_turns_step_3", "Pri. Turns Step-3"],
			["pri_total_turns", "Total Pri. Turns"], ["pri_swg", "Conductor (SWG)"], ["pri_parallel", "No. of Parallel Conductor"], ["pri_area_mm2", "Area of Conductor (mm²)"],
			["pri_layers", "No of Layers"], ["pri_coil_od_after_winding_mm", "Pri. Coil OD after Winding (mm)"], ["pri_finished_od_mm", "Finished OD (mm)"],
			["pri_finished_length_mm", "Finished Length (mm)"], ["pri_insulation_wt_kg", "Total KP/LP/CP/PL Wt (kg)"], ["pri_copper_wt_kg", "Total Primary Copper Wt (kg)"],
			["pri_coil_wt_kg", "Total Primary Coil Wt (kg)"]]],
		["CORE", [["core_type", "Core Type"], ["core_drg_no", "Core DRG. No"], ["window_width_mm", "Window Width - W (mm)"], ["window_height_mm", "Window Height - H (mm)"],
			["side_limb_strip_length_mm", "Strip Length of Side Limb - Ls (mm)"], ["area_central_limb_cm2", "Net Area Central Limb (cm²)"], ["area_yoke_cm2", "Net Area Yoke (cm²)"],
			["area_side_limb_cm2", "Net Area Side Limb (cm²)"], ["mean_magnetic_length_cm", "Mean Magnetic Length (cm)"], ["circumscribing_dia_mm", "Dia of Circumscribing Circle (mm)"],
			["core_weight_kg", "Core Weight (kg)"]]],
		["MOUNTING AND RESIN", [["mounting_plate", "Mounting Plate"], ["resin_weight_kg", "Resin Weight (kg)"]]],
	];
	const SEC = [["voltage", "Secondary Voltage"], ["fuse", "Fuse"], ["burden_va", "Burden VA"], ["simultaneous_va", "Simultaneous VA"], ["accuracy_class", "Accuracy Class"],
		["connection", "Connection"], ["turns", "No. of Sec. Turns"], ["swg", "Conductor (SWG)"], ["parallel", "No. of Parallel Conductor"], ["area_mm2", "Area of Conductor (mm²)"],
		["layers", "No of Layers"], ["copper_wt_kg", "Weight of Copper (kg)"], ["od_mm", "Dimension OD (mm)"]];
	const INS = [["paper_width_mm", "Polyester Paper Width (mm)"], ["kp_per_segment", "No of KP / Lami Kraft per Segment"], ["thickness_mil", "Insulation Thickness (mil)"],
		["cp_5mil_layers", "No of Layers of 5 mil CP per Layer"]];
	const esc = (v) => frappe.utils.escape_html(v == null ? "" : String(v));
	const val = (v) => (v === null || v === undefined || v === "" || v === 0) ? "" : (typeof v === "number" ? String(+v.toFixed(4)) : v);
	const field = (label, v) => `<div class="frappe-control" style="margin-bottom:10px"><div class="control-label" style="font-size:12px;color:var(--text-muted)">${esc(label)}</div>
		<div class="control-value like-disabled-input" style="min-height:28px;padding:4px 8px;border-radius:6px;background:var(--control-bg)">${esc(val(v))}</div></div>`;
	const cols = (pairs, row, n) => {
		const per = Math.ceil(pairs.length / n), out = [];
		for (let c = 0; c < n; c++) out.push(`<div class="col-sm-${12 / n}">${pairs.slice(c * per, (c + 1) * per).map(([k, l]) => field(l, row[k])).join("")}</div>`);
		return `<div class="row">${out.join("")}</div>`;
	};
	const head = (t) => `<div style="font-weight:600;font-size:13px;margin:14px 0 8px;padding-bottom:4px;border-bottom:1px solid var(--border-color)">${esc(t)}</div>`;
	function draw(frm) {
		const w = frm.fields_dict.custom_mvpt_view;
		if (!w) return;
		const d = (frm.doc.custom_mvpt_details || [])[0];
		if (!d) { w.$wrapper.html(`<div class="text-muted" style="padding:6px 0">No MVPT design filled yet.</div>`); return; }
		let h = "";
		for (const [title, pairs] of D) {
			if (title === "COMPENSATION WINDING" && !d.comp_turns) continue;
			h += head(title) + cols(pairs, d, 3);
			if (title === "SECONDARY WINDING") {
				for (const s of frm.doc.custom_mvpt_secondaries || []) h += head((s.secondary || "Secondary").toUpperCase()) + cols(SEC, s, 3);
			}
		}
		const ins = frm.doc.custom_mvpt_insulation || [];
		if (ins.length) {
			h += head("INTER-SEGMENT / INTERLAYER INSULATION");
			h += `<table class="table table-bordered" style="font-size:12px"><tr><th></th>${ins.map((r) => `<th>${esc(r.step)}</th>`).join("")}</tr>` +
				INS.map(([k, l]) => `<tr><td>${esc(l)}</td>${ins.map((r) => `<td>${esc(val(r[k]))}</td>`).join("")}</tr>`).join("") + `</table>`;
		}
		w.$wrapper.html(`<div class="mvpt-view">${h}</div>`);
	}
	frappe.ui.form.on("Item", {
		refresh: draw,
		after_save: draw,
		custom_mvpt_details_on_form_rendered: draw,
	});
	frappe.ui.form.on("Item MVPT Detail", { form_render: (frm) => draw(frm) });
})();
