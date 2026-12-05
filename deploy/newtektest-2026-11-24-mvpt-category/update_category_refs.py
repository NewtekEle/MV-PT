"""Scripts / reports on test that test Item category "MVCT/PT" also accept the new "MVCT" and "MVPT" (24 Nov 2026).

    python update_category_refs.py --check
    python update_category_refs.py          # backups -> before/<doctype>__<name>.txt

Each change is an exact string replacement; a document whose expected text is missing is reported, not touched.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "newtektest-2026-11-14-mvct-po1321"))
from ntk import call, S
if "newtektest" not in S:
    raise SystemExit("refusing: newtektest only, not %s" % S)
HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = "--check" in sys.argv

CHANGES = [
    # (doctype, name, field, old, new)
    ("Server Script", "mv_dn_from_po_review", "script",
     'return cat == "MVCT/PT" or name[2:4].isdigit()',
     'return cat in ("MVCT/PT", "MVCT") or name[2:4].isdigit()'),
    ("Server Script", "newtek_backfill_mtc", "script",
     'ct_always_manual  = ["Control PT", "MVCT/PT", "SPCT"]',
     'ct_always_manual  = ["Control PT", "MVCT/PT", "MVCT", "MVPT", "SPCT"]'),
    ("Server Script", "newtek_mtc_on_invoice_submit", "script",
     'ct_always_manual  = ["Control PT", "MVCT/PT", "SPCT"]',
     'ct_always_manual  = ["Control PT", "MVCT/PT", "MVCT", "MVPT", "SPCT"]'),
    ("Report", "Orders Pending at Sub-contractor", "query",
     "it_v.custom_item_catagorys IN ('MVCT/PT','MV Assembly')",
     "it_v.custom_item_catagorys IN ('MVCT/PT','MVCT','MVPT','MV Assembly')"),
    ("Report", "Orders Pending at Sub-contractor", "query",
     "IFNULL(it_v.custom_item_catagorys,'') NOT IN ('MVCT/PT','MV Assembly')",
     "IFNULL(it_v.custom_item_catagorys,'') NOT IN ('MVCT/PT','MVCT','MVPT','MV Assembly')"),
    ("Report", "Monthly Copper Strip Requirement (MV)", "report_script",
     'MV_CATEGORIES = ["MVCT/PT"]', 'MV_CATEGORIES = ["MVCT/PT", "MVCT", "MVPT"]'),
    ("Report", "Monthly Copper Wire Requirement", "report_script",
     'MV_CATEGORIES = ["MVCT/PT"]', 'MV_CATEGORIES = ["MVCT/PT", "MVCT", "MVPT"]'),
]

docs = {}
for dt, name, field, old, new in CHANGES:
    key = (dt, name)
    if key not in docs:
        docs[key] = call("/api/resource/%s/%s" % (dt, name))["data"]
        os.makedirs(os.path.join(HERE, "before"), exist_ok=True)
        with open(os.path.join(HERE, "before", "%s__%s.txt" % (dt, name.replace("/", "_"))), "w", encoding="utf-8") as f:
            f.write(docs[key].get(field) or "")
    text = docs[key].get(field) or ""
    if new in text:
        print("already:", dt, name); continue
    if text.count(old) != 1:
        print("NOT FOUND (left alone):", dt, name, "|", old); continue
    docs[key][field] = text.replace(old, new)
    docs[key]["_changed_" + field] = True
    print("change:", dt, name, "|", old, "->", new)

for (dt, name), d in docs.items():
    fields = [k[len("_changed_"):] for k in d if k.startswith("_changed_")]
    if fields and not CHECK:
        call("/api/resource/%s/%s" % (dt, name), data={f: d[f] for f in fields}, method="PUT")
        print("saved:", dt, name)
