"""Fill 11 kV MVPT Items with turns + wire from PT TURN RATIO STD.xlsx (test only, 25 Nov 2026).

User: "only fill the 11kv" (after MVPT_fill_item_list.xlsx). Only the turn table's values are written - there is
no design sheet for these Items:
  Item MVPT Detail     pri_total_turns, pri_swg
  Item MVPT Secondary  Secondary 1 / Secondary 2: turns, swg
Taken: tab 11-KV rows with status EXACT or NEXT VA, EXCEPT rows the list flags (table VA >= 2x the Item's VA,
3-phase name, table row without SEC 2) - those are listed as skipped. Items that already carry MVPT rows
(FG03033, full design) are not touched.

    python fill_11kv_turns.py --check
    python fill_11kv_turns.py
"""
import csv, json, os, re, sys, urllib.error
from concurrent.futures import ThreadPoolExecutor
import openpyxl
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "newtektest-2026-11-14-mvct-po1321"))
from ntk import call, S
if "newtektest" not in S:
    raise SystemExit("refusing: newtektest only, not %s" % S)
HERE = os.path.dirname(os.path.abspath(__file__))


def split(v):
    """'16-SWG x 120' -> ('16', 120)"""
    if not v or " x " not in v:
        return None, None
    w, t = v.split(" x ", 1)
    w = re.sub(r"\s*-?\s*SWG", "", w.strip(), flags=re.I)
    try:
        t = float(t)
        t = int(t) if t.is_integer() else t
    except ValueError:
        t = None
    return w or None, t


ws = openpyxl.load_workbook(os.path.join(HERE, "MVPT_fill_item_list.xlsx")).active
hdr = [c.value for c in ws[1]]
rows = [dict(zip(hdr, r)) for r in ws.iter_rows(min_row=2, values_only=True)]
take, skip = [], []
for r in rows:
    if r["Status"] not in ("EXACT", "NEXT VA") or not str(r["Table tab / row"] or "").startswith("11-KV"):
        continue
    (skip if r["Check"] else take).append(r)

plan = []
for r in take:
    s1w, s1t = split(r["SEC 1 (SWG x turns)"])
    s2w, s2t = split(r["SEC 2 (SWG x turns)"])
    pw, pt = split(r["PRI (SWG x turns)"])
    secs = [{"secondary": "Secondary 1", "turns": s1t, "swg": s1w}]
    if s2t:
        secs.append({"secondary": "Secondary 2", "turns": s2t, "swg": s2w})
    plan.append({"item": r["Item Code"], "name": r["Item Name"], "status": r["Status"], "row": r["Table tab / row"],
                 "table": "%s %s %s" % (r["Table ratio"], r["Table VA"], r["Table class"]),
                 "custom_mvpt_details": [{"pri_total_turns": pt, "pri_swg": pw}], "custom_mvpt_secondaries": secs})


def write(p):
    try:
        cur = call("/api/resource/Item/" + p["item"])["data"]
        if cur.get("custom_mvpt_details") or cur.get("custom_mvpt_secondaries"):
            return dict(p, result="already has MVPT rows - left alone")
        if "--check" in sys.argv:
            return dict(p, result="would write")
        call("/api/resource/Item/" + p["item"], data={k: p[k] for k in ("custom_mvpt_details", "custom_mvpt_secondaries")}, method="PUT")
        back = call("/api/resource/Item/" + p["item"])["data"]
        d = back["custom_mvpt_details"][0]
        ok = d.get("pri_total_turns") == p["custom_mvpt_details"][0]["pri_total_turns"] and len(back["custom_mvpt_secondaries"]) == len(p["custom_mvpt_secondaries"])
        return dict(p, result="written" if ok else "written - READ-BACK DIFFERS")
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        try:
            msg = json.loads(json.loads(json.loads(body)["_server_messages"])[0])["message"]
        except Exception:
            msg = body[-200:]
        return dict(p, result="FAILED: " + re.sub(r"<[^>]+>", "", msg)[:200])


with ThreadPoolExecutor(1) as ex:
    out = list(ex.map(write, plan))
with open(os.path.join(HERE, "fill_11kv_turns_result.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["Item Code", "Item Name", "Status", "Table row", "Table ratio / VA / class", "SEC 1", "SEC 2", "PRI", "Result"])
    for o in out:
        s = o["custom_mvpt_secondaries"]
        d = o["custom_mvpt_details"][0]
        w.writerow([o["item"], o["name"], o["status"], o["row"], o["table"],
                    "%s x %s" % (s[0]["swg"], s[0]["turns"]), ("%s x %s" % (s[1]["swg"], s[1]["turns"])) if len(s) > 1 else "",
                    "%s x %s" % (d["pri_swg"], d["pri_total_turns"]), o["result"]])
    for r in skip:
        w.writerow([r["Item Code"], r["Item Name"], r["Status"], r["Table tab / row"], "%s %s %s" % (r["Table ratio"], r["Table VA"], r["Table class"]),
                    r["SEC 1 (SWG x turns)"], r["SEC 2 (SWG x turns)"], r["PRI (SWG x turns)"], "SKIPPED: " + r["Check"]])
from collections import Counter
print("11 kV matched:", len(take) + len(skip), "| to fill:", len(take), "| skipped (flagged):", len(skip))
print(Counter(o["result"].split(":")[0] for o in out))
for o in out:
    if not o["result"].startswith(("written", "would")):
        print(o["item"], o["result"])
