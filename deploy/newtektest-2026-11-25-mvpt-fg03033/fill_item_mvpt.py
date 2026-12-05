"""Fill an MVPT Item's attributes (section "MVPT Design (HT PT)") from an MV PT design sheet - test only, 25 Nov 2026.

User: "Fill the attribute of this FG03033 item code and only secondary turns, wire, primary turns and wires fill
from the second sheet" -> every value from the design sheet (11KV PT attribute fill test-FG03033.xlsx), EXCEPT
secondary 1 / 2 turns + SWG and primary turns + SWG, which come from PT TURN RATIO STD.xlsx (tab by kV).

Turn-ratio row: same ratio and class as the Item; the Item's VA, else the next higher VA in the table (the CNT rule).

    python fill_item_mvpt.py FG03033 "11KV PT attribute fill test-FG03033.xlsx" --check
    python fill_item_mvpt.py FG03033 "11KV PT attribute fill test-FG03033.xlsx"
"""
import json, os, re, sys
import openpyxl
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "newtektest-2026-11-14-mvct-po1321"))
from ntk import call, S
if "newtektest" not in S:
    raise SystemExit("refusing: newtektest only, not %s" % S)
HERE = os.path.dirname(os.path.abspath(__file__))
TURNS_BOOK = os.path.join(HERE, "PT TURN RATIO STD.xlsx")


def num(v):
    if v in (None, "", "-"):
        return None
    if isinstance(v, (int, float)):
        return v
    m = re.search(r"-?\d+(\.\d+)?", str(v))
    return float(m.group()) if m else None


def txt(v):
    if v in (None, "-") or v == 0:
        return None
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


def swg(v):
    """'16-SWG' / 16 -> '16'"""
    t = txt(v)
    return re.sub(r"\s*-?\s*SWG", "", t, flags=re.I) if t else None


def read_design(path):
    ws = openpyxl.load_workbook(path, data_only=True).worksheets[0]
    v = lambda a: ws[a].value
    det = {
        "hsv_kv": num(v("E5")), "insulation_level": txt(v("H5")), "voltage_factor": txt(v("B6")),
        "frequency_hz": num(v("E6")), "drawing_no": txt(v("J6")), "primary_voltage": txt(v("C8")),
        "former_dia_1_mm": num(v("A16")), "former_dia_2_mm": num(v("B16")), "former_length_mm": num(v("C16")),
        "winding_length_mm": num(v("D16")),
        "sec_insulation_wt_kg": num(v("I26")), "sec_copper_wt_kg": num(v("I27")), "sec_coil_wt_kg": num(v("I28")),
        "sec_coil_finished_od_mm": num(v("I29")), "sec_coil_finished_length_mm": num(v("I30")),
        "comp_turns": num(v("C26")) or None, "comp_swg": txt(v("C27")), "comp_area_mm2": num(v("C28")) or None,
        "comp_layers": num(v("C29")) or None, "comp_copper_wt_kg": num(v("C30")) or None,
        "pri_turns_step_1": num(v("C33")), "pri_turns_step_2": num(v("D33")), "pri_turns_step_3": num(v("E33")),
        "pri_total_turns": num(v("F33")), "pri_swg": swg(v("C34")), "pri_parallel": num(v("C35")),
        "pri_area_mm2": num(v("C36")), "pri_layers": num(v("C37")),
        "pri_coil_od_after_winding_mm": num(v("J32")), "pri_finished_od_mm": num(v("J33")),
        "pri_finished_length_mm": num(v("J34")),
        "pri_insulation_wt_kg": num(v("J36")), "pri_copper_wt_kg": num(v("J37")), "pri_coil_wt_kg": num(v("J38")),
        "core_drg_no": txt(v("B48")), "core_type": txt((v("B49") or "").replace("Core Type -", "")),
        "window_width_mm": num(v("D51")), "window_height_mm": num(v("D53")), "side_limb_strip_length_mm": num(v("D54")),
        "area_central_limb_cm2": num(v("D56")), "area_yoke_cm2": num(v("D57")), "area_side_limb_cm2": num(v("D58")),
        "mean_magnetic_length_cm": num(v("D59")), "circumscribing_dia_mm": num(v("D60")), "core_weight_kg": num(v("D61")),
        "resin_weight_kg": num(v("C63")),
    }
    # connection / mounting block: "PRI A-N", "sec1 1a-1n", "sec2 2a-2n", MOUNTING PLATE STD (the block moves a row between sheets)
    conn, mount = {}, None
    for row in ws.iter_rows(min_row=60, max_row=67):
        for c in row:
            t = str(c.value or "").strip().upper()
            if t in ("PRI", "SEC1", "SEC 1", "SEC2", "SEC 2", "SEC3", "SEC 3", "SEC4", "SEC 4"):
                conn[t.replace(" ", "")] = txt(ws.cell(c.row, c.column + 1).value)
            if t == "MOUNTING PLATE":
                mount = txt(ws.cell(c.row + 1, c.column).value)
    det["primary_connection"] = conn.get("PRI")
    det["mounting_plate"] = mount
    secs = []
    cols = {1: "C", 2: "E", 3: "G", 4: "J"}
    for i in range(1, 5):
        r = 8 + i
        volt = txt(v("C%d" % r))
        if not volt:
            continue
        c = cols[i]
        secs.append({
            "secondary": "Secondary %d" % i, "voltage": volt, "fuse": txt(v("F%d" % r)), "burden_va": num(v("G%d" % r)),
            "simultaneous_va": num(v("H%d" % r)), "accuracy_class": txt(v("J%d" % r)), "connection": conn.get("SEC%d" % i),
            "turns": num(v(c + "18")), "swg": swg(v(c + "19")), "parallel": num(v(c + "20")), "area_mm2": num(v(c + "21")),
            "layers": num(v(c + "22")), "copper_wt_kg": num(v(c + "23")), "od_mm": num(v(c + "24")),
        })
    ins = []
    for col, step in zip("BCDEFGIJK", range(1, 10)):
        vals = [num(v("%s%d" % (col, r))) for r in (43, 44, 45, 46)]
        if any(vals):
            ins.append({"step": "Step-%d" % step, "paper_width_mm": vals[0], "kp_per_segment": vals[1],
                        "thickness_mil": vals[2], "cp_5mil_layers": vals[3]})
    return det, secs, ins, txt(v("B4"))


def norm_ratio(s):
    return re.sub(r"\s+", "", str(s or "").upper()).replace("RT3", "V3").replace("KV", "KV")


def norm_class(s):
    return re.sub(r"\s+|^CL", "", str(s or "").upper()).replace("1.0", "1").replace(".0/", "/")


def turn_row(kv, ratio, va, klass):
    wb = openpyxl.load_workbook(TURNS_BOOK, data_only=True)
    ws = next((w for w in wb.worksheets if re.sub(r"[^0-9.]", "", w.title.replace("-KV", "")) == ("%g" % kv)), None)
    if ws is None:
        raise SystemExit("no tab for %g kV in the turn-ratio book" % kv)
    hdr = None
    rows = []
    for row in ws.iter_rows():
        vals = [c.value for c in row]
        if "RATIO" in [str(x).strip() for x in vals if x is not None] and hdr is None:
            hdr = {str(x).strip(): i for i, x in enumerate(vals) if x is not None}
            continue
        if hdr and vals[hdr["RATIO"]]:
            rows.append((row[0].row, {k: vals[i] for k, i in hdr.items()}))
    cand = [(r, d) for r, d in rows if norm_ratio(d["RATIO"]) == norm_ratio(ratio) and norm_class(d["CLASS"]) == norm_class(klass)
            and num(str(d["VA"]).split("-")[0]) is not None and num(str(d["VA"]).split("-")[0]) >= va]
    if not cand:
        raise SystemExit("no turn-ratio row for %s %s VA %s on tab %s" % (ratio, va, klass, ws.title))
    cand.sort(key=lambda x: (num(str(x[1]["VA"]).split("-")[0]), x[0]))
    r, d = cand[0]
    return ws.title.strip(), r, d


if __name__ == "__main__":
    item_code, design = sys.argv[1], sys.argv[2]
    item = call("/api/resource/Item/" + item_code)["data"]
    if item.get("custom_item_catagorys") != "MVPT":
        raise SystemExit("%s is category %s, not MVPT" % (item_code, item.get("custom_item_catagorys")))
    det, secs, ins, sheet_model = read_design(os.path.join(HERE, design))
    ratio, klass = item["custom_ratio"], item["custom_class"]
    va = num(item["custom_burden"].split("-")[0])
    kv = num(ratio.split("/")[0])
    tab, row, t = turn_row(kv, ratio, va, klass)
    src = "PT TURN RATIO STD.xlsx tab %s row %d: %s %s %s" % (tab, row, t["RATIO"], t["VA"], t["CLASS"])
    print("Item  :", item_code, item["item_name"])
    print("sheet :", sheet_model)
    print("turns :", src)
    changes = []
    for i, key in ((0, "SEC 1"), (1, "SEC 2")):
        if i < len(secs):
            new_t, new_w = num(t.get(key + " TURNS")), swg(t.get(key + " SWG"))
            changes.append("Secondary %d: turns %s -> %s, SWG %s -> %s" % (i + 1, secs[i]["turns"], new_t, secs[i]["swg"], new_w))
            secs[i]["turns"], secs[i]["swg"] = new_t, new_w
    new_pt, new_pw = num(t.get("PRI TURNS")), swg(t.get("PRI SWG"))
    changes.append("Primary: total turns %s -> %s, SWG %s -> %s" % (det["pri_total_turns"], new_pt, det["pri_swg"], new_pw))
    steps = [det["pri_turns_step_%d" % k] or 0 for k in (1, 2, 3)]
    if new_pt != det["pri_total_turns"]:
        changes.append("  ! the sheet's step turns %s add up to %s, not %s - steps kept as the sheet has them" % (steps, sum(steps), new_pt))
    det["pri_total_turns"], det["pri_swg"] = new_pt, new_pw
    for c in changes:
        print("  " + c)
    det = {k: v for k, v in det.items() if v is not None}
    secs = [{k: v for k, v in s.items() if v is not None} for s in secs]
    plan = {"item": item_code, "turns_source": src, "custom_mvpt_details": [det], "custom_mvpt_secondaries": secs,
            "custom_mvpt_insulation": ins}
    json.dump(plan, open(os.path.join(HERE, "%s_mvpt_plan.json" % item_code), "w"), indent=1, default=str)
    print(json.dumps(plan, indent=1, default=str))
    if "--check" in sys.argv:
        raise SystemExit
    call("/api/resource/Item/" + item_code, data={k: plan[k] for k in ("custom_mvpt_details", "custom_mvpt_secondaries", "custom_mvpt_insulation")}, method="PUT")
    back = call("/api/resource/Item/" + item_code)["data"]
    print("written:", len(back["custom_mvpt_details"]), "detail,", len(back["custom_mvpt_secondaries"]), "secondaries,",
          len(back["custom_mvpt_insulation"]), "insulation steps")
