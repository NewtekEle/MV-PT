"""Read the MV PT master workbooks (one design per tab, "Voltage Transformer Design" layout) - 25 Nov 2026.

Values are found by their LABELS (rows shift between tabs), never by fixed cells. Each design gives:
  key   = kV, secondary voltages, VA per secondary, class per secondary  (what an Item name carries)
  model = NE..KVPT.. text from the title cell when the tab has one
  det / secs / ins = the Item MVPT Detail / Secondary / Insulation rows
"""
import glob, math, os, re
import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
MASTERS = ["11 KV PT  ALL MASTER-STD.xlsx", "22 KV PT 22KV-RT3  110-RT3 100VA CL0.5 SINGLE PHASE - Copy.xlsx",
           "33 KV RT3  110-RT3 110-RT3 50VA CL0.5.xlsx", "33 KV RT3  110-RT3 110-RT3 100VA CL0.5.xlsx"]


def num(v):
    if v in (None, "", "-") or isinstance(v, bool):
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
    s = str(v).strip()
    return s or None


def norm(s):
    return re.sub(r"[\s\xa0]+", " ", str(s or "")).strip().lower()


def norm_volt(s):
    """'110 V / rt3' -> '110/V3', '33 kV / RT3' -> '33KV/V3', '110 V/3' -> '110/3'"""
    s = re.sub(r"\s+", "", str(s or "").upper()).replace("RT3", "V3").replace("√3", "V3")
    s = re.sub(r"(\d)V(?=/|$)", r"\1", s)
    return s


def norm_class(c):
    c = str(c if c is not None else "").upper().replace("CL", "").replace(" ", "").strip(".")
    if re.fullmatch(r"\d+(\.\d+)?", c):
        f = float(c)
        c = ("%g" % f) if f != int(f) else "%d" % f
    return {"1.0": "1"}.get(c, c)


class Sheet:
    def __init__(self, ws):
        self.ws = ws
        self.rows = {}
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.strip():
                    self.rows.setdefault(norm(c.value), []).append((c.row, c.column))

    def find(self, label, after=0, col_max=None):
        lab = norm(label)
        hits = sorted(rc for k, v in self.rows.items() if k.startswith(lab) for rc in v
                      if rc[0] > after and (col_max is None or rc[1] <= col_max))
        return hits[0] if hits else None

    def right(self, label, after=0, col_max=None, want=num):
        """first value to the right of the label on its row"""
        rc = self.find(label, after, col_max)
        if not rc:
            return None
        for c in range(rc[1] + 1, self.ws.max_column + 1):
            v = self.ws.cell(rc[0], c).value
            if v not in (None, "") and not (isinstance(v, str) and norm(v) in ("kg.", "mm", "kv", "hz", "cm", "cm2")):
                return want(v)
        return None

    def cell(self, r, c):
        return self.ws.cell(r, c).value


def read_tab(ws):
    S = Sheet(ws)
    if not S.find("Primary Voltage") or not S.find("No. of Pri. Turns"):
        return None
    d = {}
    title = None
    for r in range(1, 6):
        for c in range(1, 4):
            v = S.cell(r, c)
            if isinstance(v, str) and re.search(r"KV\s*PT|KVPT", v, re.I):
                title = re.sub(r"\s+", " ", v).strip()
    d["hsv_kv"] = S.right("HSV:-")
    d["insulation_level"] = S.right("IL:-", want=txt)
    d["voltage_factor"] = S.right("VF:-", want=txt)
    d["frequency_hz"] = S.right("Frqe.")
    d["drawing_no"] = S.right("Drg. No:-", want=txt)
    pr = S.find("Primary Voltage")
    d["primary_voltage"] = S.right("Primary Voltage", want=txt)
    # ratings block: rows "Secondary n Voltage" (col A), value col C; "Secondary n" fuse / VA / sim VA; class after "Class"
    secs = []
    for i in range(1, 5):
        rc = S.find("Secondary %d Voltage" % i)
        if not rc:
            continue
        r = rc[0]
        vals = [S.cell(r, c) for c in range(1, ws.max_column + 1)]
        volt = txt(S.cell(r, rc[1] + 2)) or txt(S.cell(r, rc[1] + 1))
        if not volt or volt == "0" or norm(volt).startswith("secondary"):
            continue
        lab = [j for j, v in enumerate(vals) if isinstance(v, str) and norm(v) == "secondary %d" % i]
        fuse = va = sim = None
        if lab:
            after = [v for v in vals[lab[0] + 1:]]
            fuse = txt(after[0]) if after else None
            nums = [num(v) for v in after[1:] if num(v) is not None]
            va = nums[0] if nums else None
            sim = nums[1] if len(nums) > 1 else None
        cl = [j for j, v in enumerate(vals) if isinstance(v, str) and norm(v) == "class"]
        klass = txt(vals[cl[0] + 1]) if cl and cl[0] + 1 < len(vals) else None
        secs.append({"secondary": "Secondary %d" % i, "voltage": volt, "fuse": fuse, "burden_va": va,
                     "simultaneous_va": sim, "accuracy_class": klass})
    # secondary former
    fr = S.find("Rect Former Details")
    if fr:
        r = fr[0] + 2
        d["former_dia_1_mm"], d["former_dia_2_mm"], d["former_length_mm"], d["winding_length_mm"] = (num(S.cell(r, c)) for c in (1, 2, 3, 4))
    # secondary winding table: header row "SEC - 1".. gives the columns
    hdr = S.find("SEC - 1")
    if hdr:
        cols = {}
        for c in range(1, ws.max_column + 1):
            v = S.cell(hdr[0], c)
            m = re.match(r"SEC\s*-\s*(\d)", str(v or ""), re.I)
            if m:
                cols[int(m.group(1))] = c
        rows = {}
        for key, lab in (("turns", "No. of sec. Turns"), ("swg", "Conductor (SWG)"), ("parallel", "No. of Parallel Conductor"),
                         ("area_mm2", "Area of conductor"), ("layers", "No of Layers"), ("copper_wt_kg", "weight of copper"),
                         ("od_mm", "Dimension  OD")):
            rc = S.find(lab, after=hdr[0], col_max=1)
            rows[key] = rc[0] if rc else None
        for i, s in enumerate(secs):
            c = cols.get(i + 1)
            if not c:
                continue
            for key, r in rows.items():
                if r:
                    v = S.cell(r, c)
                    s[key] = txt(v) if key == "swg" else num(v)
    comp = S.find("Compensation")
    if comp:
        r0 = comp[0]
        for key, lab in (("comp_turns", "No. of sec. Turns"), ("comp_swg", "Conductor (SWG)"), ("comp_area_mm2", "Area of conductor"),
                         ("comp_layers", "No of Layers"), ("comp_copper_wt_kg", "weight of copper")):
            rc = S.find(lab, after=r0, col_max=1)
            if rc and rc[0] < r0 + 8:
                v = S.cell(rc[0], 3)
                d[key] = (txt(v) if key == "comp_swg" else num(v)) or None
    d["sec_insulation_wt_kg"] = S.right("TOTAL Weight of KP/LP/CP/PL")
    d["sec_copper_wt_kg"] = S.right("TOTAL Secondary Copper Wt")
    d["sec_coil_wt_kg"] = S.right("TOTAL Secondary Coil")
    d["sec_coil_finished_od_mm"] = S.right("Secondary Coil Finished OD")
    d["sec_coil_finished_length_mm"] = S.right("Secondary Coil Finished Length")
    pt = S.find("No. of Pri. Turns")
    if pt:
        r = pt[0]
        steps = [num(S.cell(r, c)) for c in (3, 4, 5)]
        d["pri_turns_step_1"], d["pri_turns_step_2"], d["pri_turns_step_3"] = steps
        d["pri_total_turns"] = num(S.cell(r, 6)) or (sum(x for x in steps if x) or None)
        for key, lab in (("pri_swg", "Conductor (SWG)"), ("pri_parallel", "No. of Parallel Conductor"), ("pri_area_mm2", "Area of conductor"),
                         ("pri_layers", "No of Layers")):
            rc = S.find(lab, after=r, col_max=1)
            if rc:
                v = S.cell(rc[0], 3)
                d[key] = txt(v) if key == "pri_swg" else num(v)
        prow = S.find("Primary Winding Details")[0] if S.find("Primary Winding Details") else r - 2
        d["pri_coil_od_after_winding_mm"] = S.right("Primary Coil OD after Winding")
        d["pri_finished_od_mm"] = S.right("Finished OD", after=prow)
        d["pri_finished_length_mm"] = S.right("Finished Length", after=prow)
        d["pri_insulation_wt_kg"] = S.right("TOTAL Weight of KP/LP/CP/PL", after=prow)
        d["pri_copper_wt_kg"] = S.right("TOTAL Primary Copper Wt")
        d["pri_coil_wt_kg"] = S.right("Total Primary Coil wt")
    ins = []
    ir = S.find("Insulation", after=(pt[0] if pt else 0), col_max=1)
    hr = None
    if ir:
        for k in range(ir[0], ir[0] + 3):
            if any(str(S.cell(k, c) or "").strip().lower().startswith("step") for c in range(2, ws.max_column + 1)):
                hr = k
                break
    if hr:
        n = 0
        for c in range(2, ws.max_column + 1):
            st = str(S.cell(hr, c) or "").strip()
            vals = [num(S.cell(hr + j, c)) for j in (1, 2, 3, 4)]
            if not st.lower().startswith("step") and not any(vals):
                continue
            n += 1
            if any(vals):
                ins.append({"step": st if st.lower().startswith("step") else "Step-%d" % n, "paper_width_mm": vals[0],
                            "kp_per_segment": vals[1], "thickness_mil": vals[2], "cp_5mil_layers": vals[3]})
    d["core_drg_no"] = S.right("DRG. No", want=txt)
    ct = S.right("Core Type", want=txt)
    d["core_type"] = re.sub(r"(?i)core type\s*-\s*", "", ct or "").strip() or None
    for key, lab in (("window_width_mm", "Window Width"), ("window_height_mm", "Window Height"), ("side_limb_strip_length_mm", "Strip Length of Side Limb"),
                     ("area_central_limb_cm2", "Net Crossectional Area of Central"), ("area_yoke_cm2", "Net Crossectional Area of Yoke"),
                     ("area_side_limb_cm2", "Net Crossectional Area of Side"), ("mean_magnetic_length_cm", "Mean Magnetic Length"),
                     ("circumscribing_dia_mm", "Dia of Circumscribing"), ("core_weight_kg", "Core Weight"), ("resin_weight_kg", "Resin Weight")):
        d[key] = S.right(lab)
    # connections + mounting plate
    conn = {}
    for (r, c) in [rc for k, v in S.rows.items() if k in ("pri", "pri ", "sec1", "sec 1", "sec2", "sec 2", "sec3", "sec 3", "sec4", "sec 4") for rc in v]:
        conn[norm(S.cell(r, c)).replace(" ", "")] = txt(S.cell(r, c + 1))
    d["primary_connection"] = conn.get("pri")
    for i, s in enumerate(secs):
        s["connection"] = conn.get("sec%d" % (i + 1))
    mp = S.find("MOUNTING PLATE")
    d["mounting_plate"] = txt(S.cell(mp[0] + 1, mp[1])) if mp else None
    d = {k: v for k, v in d.items() if v not in (None, "")}
    secs = [{k: v for k, v in s.items() if v not in (None, "")} for s in secs]
    kv = num(d.get("primary_voltage"))
    key = (kv, tuple(norm_volt(s["voltage"]) for s in secs), tuple(s.get("burden_va") for s in secs),
           tuple(norm_class(s.get("accuracy_class")) for s in secs))
    return {"title": title, "key": key, "det": d, "secs": secs, "ins": ins}


def catalogue():
    out = []
    for f in MASTERS:
        wb = openpyxl.load_workbook(os.path.join(HERE, f), data_only=True)
        for ws in wb.worksheets:
            t = read_tab(ws)
            if t:
                t["file"], t["tab"] = f, ws.title
                out.append(t)
    return out


if __name__ == "__main__":
    from collections import Counter
    cat = catalogue()
    print(len(cat), "designs")
    print(Counter(c["key"][0] for c in cat))
    for c in cat[:6] + cat[-4:]:
        print(c["file"][:14], c["tab"], c["key"], "| pri", c["det"].get("pri_total_turns"), c["det"].get("pri_swg"),
              "| sec", [(s.get("turns"), s.get("swg")) for s in c["secs"]], "| core", c["det"].get("core_weight_kg"), "resin", c["det"].get("resin_weight_kg"), "ins", len(c["ins"]))
    dup = Counter(c["key"] for c in cat)
    print("keys with >1 tab:", sum(1 for k, v in dup.items() if v > 1))
