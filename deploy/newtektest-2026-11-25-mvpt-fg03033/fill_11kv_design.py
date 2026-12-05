"""Fill the 11 kV MVPT Items with the standard 11 kV design (test only, 25 Nov 2026).

User's choice: "11 kV sheet for all" - the 11 kV design sheet (11KV PT attribute fill test-FG03033.xlsx) is the
standard 11 kV PT design:
  - spec (HSV, IL, VF, Hz), primary voltage, secondary former, insulation steps, core, resin, mounting, primary
    connection: from the sheet, for every Item
  - secondary voltage / burden VA / simultaneous VA / class: from each Item's own ratio / burden / class (name)
  - turns + SWG (secondaries, primary): from PT TURN RATIO STD (the rows written by fill_11kv_turns.py)
  - conductor area: from the SWG (standard SWG diameters)
  - weights, layers, secondary OD, finished coil sizes: copied from the sheet as well (user, 25 Nov 2026)
  - primary step turns only where the total equals the sheet's (11935) - other totals do not add up to the steps
Applies to the Items fill_11kv_turns_result.csv lists as filled (FG03033 keeps its full design).

    python fill_11kv_design.py --check [ITEM ...]
    python fill_11kv_design.py [ITEM ...]
"""
import csv, json, math, os, re, sys, urllib.error
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "newtektest-2026-11-14-mvct-po1321"))
from ntk import call, S
from fill_item_mvpt import read_design
if "newtektest" not in S:
    raise SystemExit("refusing: newtektest only, not %s" % S)
HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = "--check" in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith("--")]

SWG_MM = {10: 3.251, 11: 2.946, 12: 2.642, 13: 2.337, 14: 2.032, 15: 1.829, 16: 1.626, 17: 1.422, 18: 1.219,
          19: 1.016, 20: 0.914, 21: 0.813, 22: 0.711, 23: 0.610, 24: 0.559, 25: 0.508, 26: 0.457, 27: 0.417,
          28: 0.376, 29: 0.345, 30: 0.315, 31: 0.295, 32: 0.274, 33: 0.254, 34: 0.234, 35: 0.213, 36: 0.193,
          37: 0.173, 38: 0.152, 39: 0.132, 40: 0.122}


def area(swg, parallel=1):
    try:
        d = SWG_MM[int(float(swg))]
    except (TypeError, ValueError, KeyError):
        return None
    a = math.pi / 4 * d * d * (parallel or 1)
    return round(a, 4) if a < 0.1 else round(a, 2)


def volt(part_num, part_den):
    den = part_den.upper().replace("V3", "RT3").replace("√3", "RT3")
    p = part_num.upper().strip()
    if p.endswith("KV"):
        n = p[:-2] + " KV"
    elif p.rstrip("V").isdigit() and len(p.rstrip("V")) >= 4:
        n = "%g KV" % (int(p.rstrip("V")) / 1000)
    else:
        n = p.rstrip("V") + " V"
    return "%s / %s" % (re.sub(r"\s+", " ", n).strip(), den)


def ratings(it):
    """secondary voltages / VA / classes from the Item (name as fallback)"""
    name = it["item_name"] or ""
    ratio = re.sub(r"\s+", "", it.get("custom_ratio") or "")
    if not re.match(r"^[\d.]+(KV|000)", ratio, re.I):
        m = re.search(r"\s((?:[\d.]+KV|\d{4,5})\s*/\s*\S+(?:\s*/\s*\S+)*)\s+[\d.\-/]+\s*VA", name, re.I)
        ratio = re.sub(r"\s+", "", m.group(1)) if m else ratio
    parts = ratio.split("/")
    pri = volt(parts[0], parts[1]) if len(parts) >= 2 else None
    secs = [volt(parts[i], parts[i + 1]) for i in range(2, len(parts) - 1, 2)]
    burden = it.get("custom_burden") or (re.search(r"([\d.\-/]+)\s*VA", name, re.I) or [None, ""])[1]
    vas = [float(x) for x in re.findall(r"[\d.]+", burden or "")]
    klass = it.get("custom_class") or (re.search(r"CL\s*(\S+)", name, re.I) or [None, ""])[1]
    cls = [c for c in re.split(r"[/&]", re.sub(r"^CL", "", (klass or "").upper().replace(" ", ""))) if c]
    fuse = None
    m = re.search(r"FUSE\s*([\d.]+\s*A)|([\d.]+\s*A)\s*FUSE", name, re.I)
    if m:
        fuse = "Fuse " + (m.group(1) or m.group(2)).replace(" ", "")
    return pri, secs, vas, cls, fuse


base_det, base_secs, base_ins, _ = read_design(os.path.join(HERE, "11KV PT attribute fill test-FG03033.xlsx"))
COMMON = ["hsv_kv", "insulation_level", "voltage_factor", "frequency_hz", "drawing_no", "former_dia_1_mm", "former_dia_2_mm",
          "former_length_mm", "winding_length_mm", "core_drg_no", "core_type", "window_width_mm", "window_height_mm",
          "side_limb_strip_length_mm", "area_central_limb_cm2", "area_yoke_cm2", "area_side_limb_cm2",
          "mean_magnetic_length_cm", "circumscribing_dia_mm", "core_weight_kg", "resin_weight_kg", "mounting_plate",
          "primary_connection", "pri_parallel",
          # user, 25 Nov 2026: "Copy from 11 kV sheet" - weights and coil sizes too, even where the wire differs
          "sec_insulation_wt_kg", "sec_copper_wt_kg", "sec_coil_wt_kg", "sec_coil_finished_od_mm", "sec_coil_finished_length_mm",
          "pri_layers", "pri_coil_od_after_winding_mm", "pri_finished_od_mm", "pri_finished_length_mm",
          "pri_insulation_wt_kg", "pri_copper_wt_kg", "pri_coil_wt_kg"]
SHEET_TOTAL = base_det["pri_total_turns"]

done = [r for r in csv.DictReader(open(os.path.join(HERE, "fill_11kv_turns_result.csv"), encoding="utf-8-sig"))
        if r["Result"].startswith("written")]
if ONLY:
    done = [r for r in done if r["Item Code"] in ONLY]
log = []
for r in done:
    code = r["Item Code"]
    it = call("/api/resource/Item/" + code)["data"]
    old_d = (it.get("custom_mvpt_details") or [{}])[0]
    old_s = it.get("custom_mvpt_secondaries") or []
    pri, sv, vas, cls, fuse = ratings(it)
    det = {k: base_det.get(k) for k in COMMON if base_det.get(k) is not None}
    det.update({"primary_voltage": pri or base_det.get("primary_voltage"),
                "pri_total_turns": old_d.get("pri_total_turns"), "pri_swg": old_d.get("pri_swg"),
                "pri_area_mm2": area(old_d.get("pri_swg"), base_det.get("pri_parallel"))})
    if old_d.get("pri_total_turns") == SHEET_TOTAL:
        for k in ("pri_turns_step_1", "pri_turns_step_2", "pri_turns_step_3"):
            det[k] = base_det.get(k)
    if "name" in old_d:
        det["name"] = old_d["name"]
    secs = []
    for i, s in enumerate(old_s):
        row = {"secondary": s.get("secondary") or "Secondary %d" % (i + 1), "turns": s.get("turns"), "swg": s.get("swg"),
               "parallel": 1, "area_mm2": area(s.get("swg")),
               "voltage": sv[i] if i < len(sv) else None,
               "burden_va": vas[i] if i < len(vas) else (vas[-1] if vas else None),
               "accuracy_class": cls[i] if i < len(cls) else None,
               "fuse": fuse or (base_secs[i]["fuse"] if i < len(base_secs) else None),
               "connection": "%da-%dn" % (i + 1, i + 1)}
        if i < len(base_secs):   # sheet's layers / copper weight / OD for the same secondary
            for k in ("layers", "copper_wt_kg", "od_mm"):
                row[k] = base_secs[i].get(k)
        row["simultaneous_va"] = row["burden_va"]
        if s.get("name"):
            row["name"] = s["name"]
        secs.append({k: v for k, v in row.items() if v is not None})
    ins = [dict(x) for x in base_ins]
    payload = {"custom_mvpt_details": [det], "custom_mvpt_secondaries": secs, "custom_mvpt_insulation": ins}
    note = "" if len(sv) == len(old_s) else "secondaries in ratio %d vs turn rows %d" % (len(sv), len(old_s))
    log.append({"item": code, "name": it["item_name"], "pri": pri, "secs": " | ".join("%s %s VA CL%s" % (s.get("voltage"), s.get("burden_va"), s.get("accuracy_class")) for s in secs), "note": note})
    if CHECK:
        print(code, it["item_name"]); print(json.dumps(payload, indent=1)[:1500] if ONLY else "  " + log[-1]["secs"] + ("  ! " + note if note else ""))
        continue
    try:
        call("/api/resource/Item/" + code, data=payload, method="PUT")
        log[-1]["result"] = "written"
    except urllib.error.HTTPError as e:
        log[-1]["result"] = "FAILED %s %s" % (e.code, e.read().decode(errors="replace")[-200:])
    print(code, log[-1]["result"], ("! " + note) if note else "")
if not CHECK:
    with open(os.path.join(HERE, "fill_11kv_design_result.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, ["item", "name", "pri", "secs", "note", "result"]); w.writeheader(); w.writerows(log)
