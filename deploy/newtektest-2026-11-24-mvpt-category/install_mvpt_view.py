"""MVPT values as labelled fields on the Item form (test, 25 Nov 2026 - user chose "show as form fields").

  custom_mvpt_view  HTML field right under the section heading "MVPT Design (HT PT)" - drawn by the Client
                    Script "Item MVPT View" (site_install/item_mvpt_view.client_script.js)
  custom_mvpt_edit  collapsible Section Break "MVPT values - edit" holding the three tables (folded)

    python install_mvpt_view.py [--check]
"""
import os, sys, urllib.error
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "newtektest-2026-11-14-mvct-po1321"))
from ntk import call, S
if "newtektest" not in S:
    raise SystemExit("refusing: newtektest only, not %s" % S)
CHECK = "--check" in sys.argv
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def exists(path):
    try:
        return call(path)["data"]
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


DEP = call("/api/resource/Custom Field/Item-custom_mvpt_section")["data"]["depends_on"]
for f in [{"fieldname": "custom_mvpt_view", "label": "MVPT Design", "fieldtype": "HTML", "insert_after": "custom_mvpt_section"},
          {"fieldname": "custom_mvpt_edit", "label": "MVPT values - edit", "fieldtype": "Section Break", "collapsible": 1,
           "insert_after": "custom_mvpt_view", "depends_on": DEP}]:
    if exists("/api/resource/Custom Field/Item-" + f["fieldname"]):
        print("already there", f["fieldname"])
    else:
        print("add", f["fieldname"])
        if not CHECK:
            call("/api/resource/Custom Field", data=dict(f, doctype="Custom Field", dt="Item"))
cur = call("/api/resource/Custom Field/Item-custom_mvpt_details")["data"]["insert_after"]
if cur != "custom_mvpt_edit":
    print("custom_mvpt_details insert_after %s -> custom_mvpt_edit" % cur)
    if not CHECK:
        call("/api/resource/Custom Field/Item-custom_mvpt_details", data={"insert_after": "custom_mvpt_edit"}, method="PUT")
js = open(os.path.join(REPO, "site_install", "item_mvpt_view.client_script.js"), encoding="utf-8").read()
cs = exists("/api/resource/Client Script/Item MVPT View")
print("client script", "update" if cs else "create")
if not CHECK:
    if cs:
        call("/api/resource/Client Script/Item MVPT View", data={"script": js, "enabled": 1}, method="PUT")
    else:
        call("/api/resource/Client Script", data={"name": "Item MVPT View", "dt": "Item", "view": "Form", "enabled": 1, "script": js})
