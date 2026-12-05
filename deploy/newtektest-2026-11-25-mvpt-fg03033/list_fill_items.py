"""Which MVPT Items can take turns + wire from PT TURN RATIO STD.xlsx (read only, test, 25 Nov 2026).

User: "show me fill item list, RT3 is same as V3". Ratio is compared with RT3 = V3, spaces / "V" after 110 /
11000 = 11KV ignored; class with "CL" and spaces dropped, 1.0 = 1. VA = the first VA of the Item's burden:
  EXACT      the table has that VA
  NEXT VA    the table's next higher VA for the same ratio + class (the FG03033 rule)
  NO ROW     nothing for that ratio + class at or above the VA
-> MVPT_fill_item_list.xlsx
"""
import os, re, sys
import openpyxl
from openpyxl.styles import Font, PatternFill
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "newtektest-2026-11-14-mvct-po1321"))
from ntk import lst
HERE = os.path.dirname(os.path.abspath(__file__))


def norm_ratio(s):
    s = re.sub(r"\s+", "", str(s or "").upper()).replace("RT3", "V3").replace("√3", "V3")
    s = re.sub(r"(\d)V(?=/|$)", r"\1", s)              # 110V/ -> 110/
    s = re.sub(r"(\d+)000(?=/)", lambda m: m.group(1) + "KV", s, count=1) if not s.startswith(("3.3", "6.6")) else s
    s = s.replace("KVKV", "KV")
    return s


def norm_class(s):
    s = re.sub(r"\s+", "", str(s or "").upper())
    s = re.sub(r"^CL\.?", "", s).replace("&", "/").replace("-", "/")
    return "/".join(p[:-2] if p.endswith(".0") else p for p in s.split("/"))


def first_va(s):
    m = re.search(r"\d+(\.\d+)?", str(s or ""))
    return float(m.group()) if m else None


def table_rows():
    wb = openpyxl.load_workbook(os.path.join(HERE, "PT TURN RATIO STD.xlsx"), data_only=True)
    out = []
    for ws in wb.worksheets:
        hdr = None
        for row in ws.iter_rows():
            vals = [c.value for c in row]
            if hdr is None and "RATIO" in [str(x).strip() for x in vals if x is not None]:
                hdr = {str(x).strip(): i for i, x in enumerate(vals) if x is not None}
                continue
            if hdr and vals[hdr["RATIO"]]:
                d = {k: vals[i] for k, i in hdr.items()}
                out.append({"tab": ws.title.strip(), "row": row[0].row, "ratio": d["RATIO"], "va": d["VA"], "class": d["CLASS"],
                            "r": norm_ratio(d["RATIO"]), "c": norm_class(d["CLASS"]), "v": first_va(d["VA"]),
                            "sec1": "%s x %s" % (d.get("SEC 1 SWG") or "", d.get("SEC 1 TURNS") or ""),
                            "sec2": "%s x %s" % (d.get("SEC 2 SWG") or "", d.get("SEC 2 TURNS") or "") if d.get("SEC 2 TURNS") else "",
                            "pri": "%s x %s" % (d.get("PRI SWG") or "", d.get("PRI TURNS") or ""), "core": d.get("CORE") or ""})
    return out


ROWS = table_rows()
items = lst("Item", [["custom_item_catagorys", "=", "MVPT"]],
            ["name", "item_name", "custom_ratio", "custom_burden", "custom_class", "disabled", "has_variants", "item_group"], 0)
res = []
for it in items:
    ratio = it["custom_ratio"]
    klass = it["custom_class"]
    burden = it["custom_burden"]
    if not re.match(r"^\s*[\d.]+\s*(KV|000)", ratio or "", re.I):   # empty / no primary: read MODEL RATIO VA CLASS from the name
        m = re.search(r"\s((?:[\d.]+KV|\d{4,5})\s*/\s*\S+(?:\s*/\s*\S+)*)\s+([\d.\-/]+\s*VA)\s+CL\s*(\S+)", it["item_name"] or "", re.I)
        if m:
            ratio, burden, klass = re.sub(r"\s+", "", m.group(1)), m.group(2), m.group(3)
    r, c, v = norm_ratio(ratio), norm_class(klass), first_va(burden)
    cand = [x for x in ROWS if x["r"] == r and x["c"] == c and x["v"] is not None and v is not None and x["v"] >= v]
    cand.sort(key=lambda x: (x["v"], x["row"]))
    hit = cand[0] if cand else None
    status = "NO ROW" if not hit else ("EXACT" if hit["v"] == v else "NEXT VA")
    notes = []
    if re.search(r"3\s*PH", it["item_name"] or "", re.I):
        notes.append("3-phase in the name - the table is 1-phase")
    if hit and v and hit["v"] >= 2 * v:
        notes.append("table VA %g is %gx the Item's %g VA" % (hit["v"], hit["v"] / v, v))
    if hit and not hit["sec2"] and "/" in (klass or ""):
        notes.append("table row has no SEC 2")
    if not hit:
        same = [x for x in ROWS if x["r"] == r]
        notes.append("ratio not in the table" if not same else ("class %s not in the table for this ratio" % klass if not [x for x in same if x["c"] == c] else "only lower VA in the table"))
    res.append({"item": it["name"], "name": it["item_name"], "ratio": ratio, "burden": burden, "class": klass,
                "template": "yes" if it["has_variants"] else "", "disabled": "yes" if it["disabled"] else "",
                "status": status, "hit": hit, "note": "; ".join(notes)})

order = {"EXACT": 0, "NEXT VA": 1, "NO ROW": 2}
res.sort(key=lambda x: (order[x["status"]], x["ratio"] or "", x["name"] or ""))
wb = openpyxl.Workbook()
ws = wb.active
ws.title = "MVPT fill list"
hdr = ["Status", "Item Code", "Item Name", "Ratio", "Burden", "Class", "Template", "Disabled",
       "Table tab / row", "Table ratio", "Table VA", "Table class", "SEC 1 (SWG x turns)", "SEC 2 (SWG x turns)", "PRI (SWG x turns)", "Core", "Check"]
ws.append(hdr)
fills = {"EXACT": "C6EFCE", "NEXT VA": "FFEB9C", "NO ROW": "F2F2F2"}
for x in res:
    h = x["hit"] or {}
    ws.append([x["status"], x["item"], x["name"], x["ratio"], x["burden"], x["class"], x["template"], x["disabled"],
               ("%s / %s" % (h["tab"], h["row"])) if h else "", h.get("ratio", ""), h.get("va", ""), h.get("class", ""),
               h.get("sec1", ""), h.get("sec2", ""), h.get("pri", ""), h.get("core", ""), x["note"]])
    ws.cell(ws.max_row, 1).fill = PatternFill("solid", fgColor=fills[x["status"]])
for c in ws[1]:
    c.font = Font(bold=True)
for col, w in zip("ABCDEFGHIJKLMNOPQ", [9, 13, 60, 26, 12, 12, 9, 9, 14, 26, 9, 11, 16, 16, 16, 9, 45]):
    ws.column_dimensions[col].width = w
ws.freeze_panes = "A2"
ws.auto_filter.ref = ws.dimensions
p = os.path.join(HERE, "MVPT_fill_item_list.xlsx")
wb.save(p)
from collections import Counter
print(p)
print(Counter(x["status"] for x in res), "of", len(res))
print(Counter((x["status"], (x["hit"] or {}).get("tab", "")) for x in res if x["hit"]))
print(Counter(x["note"] for x in res if x["status"] == "NO ROW"))
print("flagged matches:", sum(1 for x in res if x["hit"] and x["note"]))
for x in res:
    if False:
        h = x["hit"]
        print("%-7s %-13s %-62s -> %s r%s %s %s" % (x["status"], x["item"], (x["name"] or "")[:62], h["tab"], h["row"], h["va"], h["class"]))
