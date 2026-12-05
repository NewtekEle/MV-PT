"""Split Item category "MVCT/PT" into "MVCT" and "MVPT" and add the MVPT attributes (newtektest only, 24 Nov 2026).

User: "make for MVCT category and for PT MVPT category, and add attribute, yellow highlighted attribute in the
attached sheet for MVPT" - sheet MVPT Attribute.xlsx (tab AF-11KV-110-V3-110-V3 50 1.0, the MV PT design note).

    python install_mvpt.py --check     # say what would change, write nothing
    python install_mvpt.py             # categories + child DocTypes + Item section (idempotent)

tabItem on test is at MariaDB's row-size limit, so (as for MVCT) the values live in child tables:
  Item MVPT Detail      one row: specification, primary voltage, secondary former, primary winding, core, resin
  Item MVPT Secondary   one row per secondary (Secondary 1..4): voltage, fuse, VA, class, winding, connection
  Item MVPT Insulation  one row per step (Step-1..9): inter-segment / interlayer insulation
under the Item section "MVPT Design (HT PT)", shown for category MVPT.
The Items themselves are moved by recategorise.py.
"""
import os, sys, urllib.error
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "newtektest-2026-11-14-mvct-po1321"))
from ntk import call, S
if "newtektest" not in S:
    raise SystemExit("refusing: newtektest only, not %s" % S)
CHECK = "--check" in sys.argv


def F(fieldname, label, fieldtype="Data", **kw):
    d = {"fieldname": fieldname, "label": label, "fieldtype": fieldtype}
    d.update(kw)
    return d


def KG(fieldname, label, **kw):
    return F(fieldname, label, "Float", precision="3", **kw)


# the sheet's yellow cells, in the sheet's order
DETAIL = [
    F("sb_spec", "Specification", "Section Break"),
    F("hsv_kv", "HSV (kV)", "Float", in_list_view=1, columns=1), F("insulation_level", "IL (kVp)", in_list_view=1, columns=2),
    F("cb_spec_a", "", "Column Break"),
    F("voltage_factor", "VF"), F("frequency_hz", "Frequency (Hz)", "Float"),
    F("cb_spec_b", "", "Column Break"),
    F("drawing_no", "Drg. No"), F("primary_voltage", "Primary Voltage", in_list_view=1, columns=2),

    F("sb_sec", "Secondary Winding Details", "Section Break"),
    F("former_dia_1_mm", "Rect Former Dia (mm)", "Float"), F("former_dia_2_mm", "Rect Former Dia 2 (mm)", "Float"),
    F("former_length_mm", "Rect Former Length (mm)", "Float"), F("winding_length_mm", "Winding Length (mm)", "Float"),
    F("cb_sec_a", "", "Column Break"),
    KG("sec_insulation_wt_kg", "Total Weight of KP/LP/CP/PL - Secondary (kg)"),
    KG("sec_copper_wt_kg", "Total Secondary Copper Wt (kg)"), KG("sec_coil_wt_kg", "Total Secondary Coil Wt (kg)"),
    F("cb_sec_b", "", "Column Break"),
    F("sec_coil_finished_od_mm", "Secondary Coil Finished OD (mm)", "Float"),
    F("sec_coil_finished_length_mm", "Secondary Coil Finished Length (mm)", "Float"),

    F("sb_comp", "Compensation Winding Details", "Section Break"),
    F("comp_turns", "No. of Turns", "Float"), F("comp_swg", "Conductor (SWG)"),
    F("cb_comp_a", "", "Column Break"),
    F("comp_area_mm2", "Area of Conductor (mm2)", "Float", precision="4"), F("comp_layers", "No of Layers", "Int"),
    F("cb_comp_b", "", "Column Break"),
    KG("comp_copper_wt_kg", "Weight of Copper (kg)"),

    F("sb_pri", "Primary Winding Details", "Section Break"),
    F("pri_turns_step_1", "Pri. Turns Step-1", "Float"), F("pri_turns_step_2", "Pri. Turns Step-2", "Float"),
    F("pri_turns_step_3", "Pri. Turns Step-3", "Float"), F("pri_total_turns", "Total Pri. Turns", "Float", in_list_view=1, columns=1),
    F("cb_pri_a", "", "Column Break"),
    F("pri_swg", "Conductor (SWG)", in_list_view=1, columns=1), F("pri_parallel", "No. of Parallel Conductor", "Int"),
    F("pri_area_mm2", "Area of Conductor (mm2)", "Float", precision="4"), F("pri_layers", "No of Layers", "Int"),
    F("cb_pri_b", "", "Column Break"),
    F("pri_coil_od_after_winding_mm", "Primary Coil OD after Winding (mm)", "Float"),
    F("pri_finished_od_mm", "Primary Finished OD (mm)", "Float"), F("pri_finished_length_mm", "Primary Finished Length (mm)", "Float"),
    F("cb_pri_c", "", "Column Break"),
    KG("pri_insulation_wt_kg", "Total Weight of KP/LP/CP/PL - Primary (kg)"),
    KG("pri_copper_wt_kg", "Total Primary Copper Wt (kg)"), KG("pri_coil_wt_kg", "Total Primary Coil Wt (kg)"),

    F("sb_core", "Core", "Section Break"),
    F("core_drg_no", "Core DRG. No"), F("core_type", "Core Type", in_list_view=1, columns=1),
    F("window_width_mm", "Window Width - W (mm)", "Float"), F("window_height_mm", "Window Height - H (mm)", "Float"),
    F("side_limb_strip_length_mm", "Strip Length of Side Limb - Ls (mm)", "Float"),
    F("cb_core_a", "", "Column Break"),
    F("area_central_limb_cm2", "Net Cross-sectional Area of Central Limb (cm2)", "Float", precision="2"),
    F("area_yoke_cm2", "Net Cross-sectional Area of Yoke (cm2)", "Float", precision="2"),
    F("area_side_limb_cm2", "Net Cross-sectional Area of Side Limb (cm2)", "Float", precision="2"),
    F("cb_core_b", "", "Column Break"),
    F("mean_magnetic_length_cm", "Mean Magnetic Length (cm)", "Float", precision="2"),
    F("circumscribing_dia_mm", "Dia of Circumscribing Circle (mm)", "Float", precision="2"),
    KG("core_weight_kg", "Core Weight (kg)", in_list_view=1, columns=1),

    F("sb_assy", "Connection, Mounting and Resin", "Section Break"),
    F("primary_connection", "Connection (Primary)"),
    F("cb_assy_a", "", "Column Break"),
    F("mounting_plate", "Mounting Plate"),
    F("cb_assy_b", "", "Column Break"),
    KG("resin_weight_kg", "Resin Weight (kg)", in_list_view=1, columns=1),
]
SECONDARY = [
    F("secondary", "Secondary", in_list_view=1, columns=1), F("voltage", "Secondary Voltage", in_list_view=1, columns=2),
    F("fuse", "Fuse", in_list_view=1, columns=1), F("burden_va", "Burden VA", "Float", in_list_view=1, columns=1),
    F("simultaneous_va", "Simultaneous VA", "Float", in_list_view=1, columns=1),
    F("accuracy_class", "Accuracy Class", in_list_view=1, columns=1), F("connection", "Connection", in_list_view=1, columns=1),
    F("cb_a", "", "Column Break"),
    F("turns", "No. of Sec. Turns", "Float", in_list_view=1, columns=1), F("swg", "Conductor (SWG)", in_list_view=1, columns=1),
    F("parallel", "No. of Parallel Conductor", "Int"), F("area_mm2", "Area of Conductor (mm2)", "Float", precision="4"),
    F("cb_b", "", "Column Break"),
    F("layers", "No of Layers", "Int"), KG("copper_wt_kg", "Weight of Copper (kg)"), F("od_mm", "Dimension OD (mm)", "Float"),
]
INSULATION = [
    F("step", "Step", in_list_view=1, columns=1),
    F("paper_width_mm", "Polyester Paper Width (mm)", "Float", in_list_view=1, columns=2),
    F("kp_per_segment", "No of KP / Lami Kraft per Segment", "Float", in_list_view=1, columns=2),
    F("thickness_mil", "Insulation Thickness (mil)", "Float", in_list_view=1, columns=2),
    F("cp_5mil_layers", "No of Layers of 5 mil CP per Layer", "Float", in_list_view=1, columns=2),
]

DEP_MVPT = "eval:doc.custom_item_catagorys=='MVPT' || (doc.custom_mvpt_details || []).length"
DEP_MVCT = "eval:['MVCT', 'MVCT/PT'].includes(doc.custom_item_catagorys) || (doc.custom_mvct_details || []).length"
ITEM_FIELDS = [
    {"fieldname": "custom_mvpt_section", "label": "MVPT Design (HT PT)", "fieldtype": "Section Break",
     "insert_after": "custom_mvct_cores", "collapsible": 1, "depends_on": DEP_MVPT},
    {"fieldname": "custom_mvpt_details", "label": "MVPT Specification, Windings, Core and Resin", "fieldtype": "Table",
     "options": "Item MVPT Detail", "insert_after": "custom_mvpt_section"},
    {"fieldname": "custom_mvpt_secondaries", "label": "MVPT Secondaries", "fieldtype": "Table",
     "options": "Item MVPT Secondary", "insert_after": "custom_mvpt_details"},
    {"fieldname": "custom_mvpt_insulation", "label": "MVPT Inter-segment / Interlayer Insulation", "fieldtype": "Table",
     "options": "Item MVPT Insulation", "insert_after": "custom_mvpt_secondaries"},
]
CATEGORIES = [("MVCT", "MV Current Transformer"), ("MVPT", "MV Potential Transformer")]


def exists(path):
    try:
        return call(path)["data"]
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def ensure_doctype(name, fields):
    doc = exists("/api/resource/DocType/" + name)
    if doc:
        have = {f["fieldname"] for f in doc["fields"]}
        new = [dict(f, doctype="DocField") for f in fields if f["fieldname"] not in have]
        if not new:
            print("DocType %s already there" % name); return
        print("DocType %s: add %s" % (name, ", ".join(f["fieldname"] for f in new)))
        if CHECK:
            return
        doc["fields"] = doc["fields"] + new
        for i, f in enumerate(doc["fields"]):
            f["idx"] = i + 1
        call("/api/resource/DocType/" + name, data=doc, method="PUT"); return
    print("create DocType %s (%d fields)" % (name, len(fields)))
    if not CHECK:
        call("/api/resource/DocType", data={"doctype": "DocType", "name": name, "module": "Stock", "custom": 1, "istable": 1,
                                            "editable_grid": 0, "fields": [dict(f, doctype="DocField") for f in fields]})


if __name__ == "__main__":
    for name, detail in CATEGORIES:
        if exists("/api/resource/Item Category/" + name):
            print("Item Category %s already there" % name)
        else:
            print("create Item Category", name)
            if not CHECK:
                call("/api/resource/Item Category", data={"name1": name, "detail": detail})
    ensure_doctype("Item MVPT Detail", DETAIL)
    ensure_doctype("Item MVPT Secondary", SECONDARY)
    ensure_doctype("Item MVPT Insulation", INSULATION)
    for f in ITEM_FIELDS:
        name = "Item-" + f["fieldname"]
        if exists("/api/resource/Custom Field/" + name):
            print("Custom Field %s already there" % name)
        else:
            print("add Custom Field", name)
            if not CHECK:
                call("/api/resource/Custom Field", data=dict(f, doctype="Custom Field", dt="Item"))
    cur = exists("/api/resource/Custom Field/Item-custom_mvct_section")
    if cur and cur.get("depends_on") != DEP_MVCT:
        print("MVCT section depends_on: %r -> %r" % (cur.get("depends_on"), DEP_MVCT))
        if not CHECK:
            call("/api/resource/Custom Field/Item-custom_mvct_section", data={"depends_on": DEP_MVCT}, method="PUT")
