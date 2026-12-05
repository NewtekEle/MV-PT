"""Fill MVPT Items from the PT master workbooks + PT TURN RATIO STD (test only, 25 Nov 2026).

User (Marathi, translated): "All these attached Excel files are PT masters. Fill the attributes according to each
of them. Take the turns and wire from the PT TURN RATIO STD sheet, and fill the complete data. Give me the list of
Items filled, separately."

Per MVPT Item:
  1. design = the master tab with the SAME kV, secondary voltages, VA per secondary and class per secondary as the
     Item (RT3 = V3; a single VA on a multi-secondary Item applies to each). Several tabs with the same rating ->
     the one whose title model (AF / GF / A) matches the Item's model, else the first.
  2. every attribute from that tab (spec, ratings, former, windings, weights, insulation steps, core, resin, connections)
  3. turns + SWG of Secondary 1 / 2 and of the primary from PT TURN RATIO STD - the row of the same ratio + class
     and VA (or the next higher VA when it is less than 2x); no such row -> the tab's own turns stay (marked).
     Conductor area follows the SWG; primary step turns are kept only when they add up to the new total.
No design tab -> Item not touched, listed with the reason.

    python fill_from_masters.py --check      # plan -> MVPT_master_fill_plan.xlsx
    python fill_from_masters.py              # write + read back -> MVPT_master_filled.xlsx
"""
import math, os, re, sys, urllib.error
import openpyxl
from openpyxl.styles import Font, PatternFill
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "newtektest-2026-11-14-mvct-po1321"))
from ntk import call, lst, S
import pt_master as P
if "newtektest" not in S:
    raise SystemExit("refusing: newtektest only, not %s" % S)
CHECK = "--check" in sys.argv

SWG_MM = {10: 3.251, 11: 2.946, 12: 2.642, 13: 2.337, 14: 2.032, 15: 1.829, 16: 1.626, 17: 1.422, 18: 1.219, 19: 1.016,
          20: 0.914, 21: 0.813, 22: 0.711, 23: 0.610, 24: 0.559, 25: 0.508, 26: 0.457, 27: 0.417, 28: 0.376, 29: 0.345,
          30: 0.315, 31: 0.295, 32: 0.274, 33: 0.254, 34: 0.234, 35: 0.213, 36: 0.193, 37: 0.173, 38: 0.152, 39: 0.132, 40: 0.122}


def area(swg, par=1):
    try:
        d = SWG_MM[int(float(swg))]
    except (TypeError, ValueError, KeyError):
        return None
    a = math.pi / 4 * d * d * (par or 1)
    return round(a, 4) if a < 0.1 else round(a, 2)


def swg_of(v):
    return re.sub(r"(?i)\s*-?\s*SWG", "", str(v)).strip() if v not in (None, "") else None


def item_key(it):
    """(kV, sec voltages, VA per sec, class per sec, model) from the Item name (fields as they are often partial)"""
    name = re.sub(r"\s+", " ", it["item_name"] or "")
    name = re.sub(r"(?i)(\d)V3", r"/V3", name).replace("11O", "110")      # 110V3 -> 110/V3, 11O -> 110
    m = re.search(r"((?:[\d.]+\s*KV|\d{4,5})\s*/\s*(?:RT3|V3|3)(?:\s*/?\s*[\d.]+\s*V?\s*/\s*(?:RT3|V3|3))+)", name, re.I)
    if not m:
        return None
    ratio = re.sub(r"\s+", "", m.group(1).upper()).replace("RT3", "V3")
    parts = re.findall(r"([\d.]+(?:KV)?V?)/(V3|3)", ratio)
    if len(parts) < 2:
        return None
    p0 = parts[0][0]
    kv = float(p0.replace("KV", "")) if "KV" in p0 else float(p0.rstrip("V")) / 1000
    secs = tuple("%s/%s" % (re.sub(r"V$", "", a), b) for a, b in parts[1:])
    rest = name[m.end():]
    vm = re.search(r"([\d.]+(?:\s*[-/]\s*[\d.]+)*)\s*VA", rest, re.I)
    vas = [float(x) for x in re.findall(r"[\d.]+", vm.group(1))] if vm else []
    cm = re.search(r"CL\s*\.?\s*([\w.]+(?:\s*[/&-]\s*[\w.]+)*)", rest, re.I) or         re.search(r"VA\s+((?:[\d.]+|\d?P\d*)(?:\s*[/&-]\s*(?:[\d.]+|\d?P\d*))+)", rest, re.I)
    cls = [P.norm_class(x) for x in re.split(r"\s*[/&-]\s*", cm.group(1))] if cm else []
    n = len(secs)
    if len(vas) == 1 and n > 1:
        vas = vas * n
    if len(vas) != n or len(cls) != n:
        return None
    vas = tuple(int(v) if v == int(v) else v for v in vas)
    model = (re.match(r"\s*(NE[\d.]+KVPT[A-Z]*)", name, re.I) or [None, ""])[1].upper()
    return (kv if kv != int(kv) else float(int(kv)), secs, vas, tuple(cls)), model


def model_kind(model):
    m = re.search(r"KVPT([A-Z]+?)(?:\d|$)", model or "")
    return (m.group(1) if m else "").rstrip("S")


# turn table (same reader as the 11 kV fill)
sys.path.insert(0, os.path.join(HERE, "..", "newtektest-2026-11-25-mvpt-fg03033"))
import importlib.util
spec = importlib.util.spec_from_file_location("lfi_rows", os.path.join(HERE, "..", "newtektest-2026-11-25-mvpt-fg03033", "list_fill_items.py"))
src = open(spec.origin, encoding="utf-8").read().split("ROWS = table_rows()")[0]
TT = {"__file__": spec.origin}
exec(compile(src, spec.origin, "exec"), TT)
TROWS = TT["table_rows"]()


def turn_row(it, key):
    r = TT["norm_ratio"](re.sub(r"\s+", "", ("%gKV/V3/" % key[0]) + "/".join(key[1])))
    c = "/".join(key[3])
    v = key[2][0]
    cand = [x for x in TROWS if x["r"] == r and TT["norm_class"](x["class"]) == TT["norm_class"](c) and x["v"] is not None and x["v"] >= v]
    cand.sort(key=lambda x: (x["v"], x["row"]))
    if not cand:
        return None, "no turn-table row"
    h = cand[0]
    if h["v"] >= 2 * v:
        return None, "turn-table VA %g is %gx - not used" % (h["v"], h["v"] / v)
    return h, ("EXACT" if h["v"] == v else "NEXT VA %g" % h["v"])


def split(v):
    if not v or " x " not in v:
        return None, None
    w, t = v.split(" x ", 1)
    try:
        t = float(t); t = int(t) if t == int(t) else t
    except ValueError:
        t = None
    return swg_of(w), t


CAT = P.catalogue()
BY = {}
for t in CAT:
    BY.setdefault(t["key"], []).append(t)

items = lst("Item", [["custom_item_catagorys", "=", "MVPT"]], ["name", "item_name"], 0)
plan = []
for it in items:
    ik = item_key(it)
    rec = {"item": it["name"], "name": it["item_name"]}
    if not ik:
        plan.append(dict(rec, status="NOT FILLED", reason="ratio / VA / class not readable from the name")); continue
    key, model = ik
    tabs = BY.get(key)
    if not tabs:
        plan.append(dict(rec, status="NOT FILLED", reason="no master tab for %g kV %s %s VA CL %s" % (key[0], "/".join(key[1]), "-".join(map(str, key[2])), "/".join(key[3])))); continue
    kind = model_kind(model)
    tab = next((t for t in tabs if model_kind((t["title"] or "").upper().split(" ")[0]) == kind), tabs[0])
    det = {k: v for k, v in tab["det"].items()}
    secs = [dict(s) for s in tab["secs"]]
    ins = [dict(x) for x in tab["ins"]]
    tr, tnote = turn_row(it, key)
    changes = []
    if tr:
        for i, k in ((0, "sec1"), (1, "sec2")):
            if i < len(secs) and tr.get(k):
                w, t = split(tr[k])
                w, t = w or secs[i].get("swg"), t or secs[i].get("turns")
                if (secs[i].get("turns"), str(secs[i].get("swg"))) != (t, w):
                    changes.append("S%d %s x %s -> %s x %s" % (i + 1, secs[i].get("swg"), secs[i].get("turns"), w, t))
                secs[i]["turns"], secs[i]["swg"] = t, w
                secs[i]["area_mm2"] = area(w, secs[i].get("parallel")) or secs[i].get("area_mm2")
        w, t = split(tr["pri"])
        w, t = w or det.get("pri_swg"), t or det.get("pri_total_turns")   # a blank cell in the turn table keeps the master's value
        if (det.get("pri_total_turns"), str(det.get("pri_swg"))) != (t, w):
            changes.append("PRI %s x %s -> %s x %s" % (det.get("pri_swg"), det.get("pri_total_turns"), w, t))
        det["pri_total_turns"], det["pri_swg"] = t, w
        det["pri_area_mm2"] = area(w, det.get("pri_parallel")) or det.get("pri_area_mm2")
        steps = [det.get("pri_turns_step_%d" % k) or 0 for k in (1, 2, 3)]
        if t and sum(steps) != t:
            for k in (1, 2, 3):
                det.pop("pri_turns_step_%d" % k, None)
    plan.append(dict(rec, status="FILL", reason="", tab="%s | %s" % (tab["file"].replace(".xlsx", ""), tab["tab"]), tab_title=tab["title"] or "",
                     turns="turn table %s (%s r%s)" % (tnote, tr["tab"], tr["row"]) if tr else "master's own turns (%s)" % tnote,
                     changes="; ".join(changes),
                     sec="; ".join("%s x %s" % (s.get("swg"), s.get("turns")) for s in secs), pri="%s x %s" % (det.get("pri_swg"), det.get("pri_total_turns")),
                     payload={"custom_mvpt_details": [det], "custom_mvpt_secondaries": secs, "custom_mvpt_insulation": ins}))

from collections import Counter
print(len(items), "MVPT Items:", Counter(p["status"] for p in plan))
print(Counter(p["turns"].split(" (")[0] for p in plan if p["status"] == "FILL"))
print(Counter(p["reason"].split(" for ")[0] for p in plan if p["status"] != "FILL"))

if not CHECK:
    for p in plan:
        if p["status"] != "FILL":
            continue
        try:
            cur = call("/api/resource/Item/" + p["item"])["data"]
            pl = p["payload"]
            for f, rows in pl.items():   # keep row names so the rows are updated, not re-created
                old = cur.get(f) or []
                for i, r in enumerate(rows):
                    if i < len(old):
                        r["name"] = old[i]["name"]
            call("/api/resource/Item/" + p["item"], data=pl, method="PUT")
            back = call("/api/resource/Item/" + p["item"])["data"]
            d = (back.get("custom_mvpt_details") or [{}])[0]
            ok = d.get("pri_total_turns") == pl["custom_mvpt_details"][0].get("pri_total_turns") and len(back.get("custom_mvpt_secondaries") or []) == len(pl["custom_mvpt_secondaries"])
            p["result"] = "filled, read back OK" if ok else "filled - READ-BACK DIFFERS"
        except urllib.error.HTTPError as e:
            p["result"] = "FAILED HTTP %s %s" % (e.code, e.read().decode(errors="replace")[-160:])
        print(p["item"], p["result"])

wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Filled"
cols = ["Item Code", "Item Name", "Master workbook | tab", "Tab title", "Turns + wire from", "Sec (SWG x turns)", "Pri (SWG x turns)", "Changed from master", "Result"]
ws.append(cols)
for p in plan:
    if p["status"] == "FILL":
        ws.append([p["item"], p["name"], p["tab"], p["tab_title"], p["turns"], p["sec"], p["pri"], p["changes"], p.get("result", "plan (not written)")])
ws2 = wb.create_sheet("Not filled")
ws2.append(["Item Code", "Item Name", "Reason"])
for p in plan:
    if p["status"] != "FILL":
        ws2.append([p["item"], p["name"], p["reason"]])
for w, widths in ((ws, [14, 62, 52, 50, 40, 26, 16, 40, 24]), (ws2, [14, 70, 70])):
    for c in w[1]:
        c.font = Font(bold=True); c.fill = PatternFill("solid", fgColor="D9E1F2")
    for i, x in enumerate(widths):
        w.column_dimensions[openpyxl.utils.get_column_letter(i + 1)].width = x
    w.freeze_panes = "A2"; w.auto_filter.ref = w.dimensions
out = os.path.join(HERE, "MVPT_master_fill_plan.xlsx" if CHECK else "MVPT_master_filled.xlsx")
wb.save(out)
print(out)
