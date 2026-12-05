"""Make the MVPT values visible on the Item form (test, 25 Nov 2026 - user: "still not see fill attribute").

1. Section "MVPT Design (HT PT)" no longer collapsible (it opened folded, showing only the heading).
2. Grid columns: turns + SWG first (they were the last of ten columns, scrolled out of the half-width grid).
     Item MVPT Detail     : Total Pri. Turns, Pri SWG, Primary Voltage, Core Wt, Resin Wt
     Item MVPT Secondary  : Secondary, Turns, SWG, Voltage, Burden VA, Accuracy Class
     Item MVPT Insulation : unchanged (5 columns)
3. An unlabelled Section Break after the MVPT tables, so the fields that followed the old section
   (Insulation Class, ID(A), OD(A) ...) are not hidden with it for non-MVPT Items.

    python mvpt_section_visible.py [--check]
"""
import os, sys, urllib.error
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "newtektest-2026-11-14-mvct-po1321"))
from ntk import call, S
if "newtektest" not in S:
    raise SystemExit("refusing: newtektest only, not %s" % S)
CHECK = "--check" in sys.argv

LIST = {
    "Item MVPT Detail": {"pri_total_turns": 2, "pri_swg": 2, "primary_voltage": 2, "core_weight_kg": 2, "resin_weight_kg": 2},
    "Item MVPT Secondary": {"secondary": 2, "turns": 2, "swg": 1, "voltage": 2, "burden_va": 1, "accuracy_class": 2},
}
ORDER = {
    "Item MVPT Detail": ["pri_total_turns", "pri_swg"],
    "Item MVPT Secondary": ["secondary", "turns", "swg"],
}

cf = call("/api/resource/Custom Field/Item-custom_mvpt_section")["data"]
if cf.get("collapsible"):
    print("section: collapsible -> off")
    if not CHECK:
        call("/api/resource/Custom Field/Item-custom_mvpt_section", data={"collapsible": 0}, method="PUT")

for dt, cols in LIST.items():
    doc = call("/api/resource/DocType/" + dt)["data"]
    changed = []
    for f in doc["fields"]:
        want = cols.get(f["fieldname"])
        lv, c = (1, want) if want else (0, f.get("columns") or 0)
        if (f.get("in_list_view") or 0) != lv or (want and (f.get("columns") or 0) != want):
            changed.append(f["fieldname"])
            f["in_list_view"], f["columns"] = lv, c
    # grid order follows field order: move turns / SWG to the top (before the first Section / Column Break)
    first = ORDER[dt]
    moved = [f for f in doc["fields"] if f["fieldname"] in first]
    moved.sort(key=lambda f: first.index(f["fieldname"]))
    rest = [f for f in doc["fields"] if f["fieldname"] not in first]
    lead = 1 if rest and rest[0]["fieldtype"] == "Section Break" else 0
    new = rest[:lead] + moved + rest[lead:]
    if [f["fieldname"] for f in new] != [f["fieldname"] for f in doc["fields"]]:
        changed.append("order")
    if changed:
        print(dt, "->", ", ".join(changed))
        if not CHECK:
            for i, f in enumerate(new):
                f["idx"] = i + 1
            doc["fields"] = new
            call("/api/resource/DocType/" + dt, data=doc, method="PUT")
    else:
        print(dt, "already fine")

try:
    call("/api/resource/Custom Field/Item-custom_mvpt_end")
    print("end section already there")
except urllib.error.HTTPError as e:
    if e.code != 404:
        raise
    after = call("/api/resource/Custom Field", {"filters": '[["dt","=","Item"],["insert_after","=","custom_mvpt_insulation"]]', "fields": '["name","fieldname"]'})["data"]
    print("add unlabelled Section Break after custom_mvpt_insulation; re-point", [a["fieldname"] for a in after])
    if not CHECK:
        call("/api/resource/Custom Field", data={"doctype": "Custom Field", "dt": "Item", "fieldname": "custom_mvpt_end",
                                                 "label": "", "fieldtype": "Section Break", "insert_after": "custom_mvpt_insulation"})
        for a in after:
            call("/api/resource/Custom Field/" + a["name"], data={"insert_after": "custom_mvpt_end"}, method="PUT")
