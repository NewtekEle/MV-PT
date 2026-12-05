"""Move the Items of Item Category "MVCT/PT" to "MVCT" or "MVPT" by their Item NAME (newtektest only, 24 Nov 2026).

  name has KVPT / MVPT (NE11KVPTAF148 ..., NEMVPT ...)  -> MVPT
  name has KVCT / MVCT (NE11KVCT..., NEMVCT ...)         -> MVCT
  anything else (LT PTs NEPTRC, RCCT, raw materials ...)  -> left in MVCT/PT and listed for the user

    python recategorise.py --check     # plan only -> recategorise_plan.csv
    python recategorise.py             # write (PUT per Item, keeps Version history); failures -> recategorise_failed.csv
"""
import csv, json, os, re, sys, urllib.error
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "newtektest-2026-11-14-mvct-po1321"))
from ntk import call, lst, S
if "newtektest" not in S:
    raise SystemExit("refusing: newtektest only, not %s" % S)
HERE = os.path.dirname(os.path.abspath(__file__))


def target(item_name):
    n = re.sub(r"\s+", "", (item_name or "").upper())
    if "KVPT" in n or "MVPT" in n:
        return "MVPT"
    if "KVCT" in n or "MVCT" in n:
        return "MVCT"
    return None


rows = lst("Item", [["custom_item_catagorys", "=", "MVCT/PT"]], ["name", "item_name", "item_group", "disabled"], 0)
plan = [dict(r, to=target(r["item_name"])) for r in rows]
with open(os.path.join(HERE, "recategorise_plan.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, ["name", "item_name", "item_group", "disabled", "to"])
    w.writeheader(); w.writerows(plan)
count = {}
for p in plan:
    count[p["to"] or "stays MVCT/PT"] = count.get(p["to"] or "stays MVCT/PT", 0) + 1
print("Items in MVCT/PT:", len(plan), count)
if "--check" in sys.argv:
    raise SystemExit


def move(p):
    try:
        call("/api/resource/Item/" + p["name"], data={"custom_item_catagorys": p["to"]}, method="PUT")
        return None
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        try:
            msg = json.loads(json.loads(body).get("_server_messages", "[]"))[0]
            msg = json.loads(msg).get("message", msg)
        except Exception:
            msg = body[-300:]
        return dict(p, error="HTTP %s %s" % (e.code, re.sub(r"<[^>]+>", "", str(msg))[:300]))
    except Exception as e:
        return dict(p, error=str(e)[:300])


todo = [p for p in plan if p["to"]]
with ThreadPoolExecutor(6) as ex:
    failed = [r for r in ex.map(move, todo) if r]
with open(os.path.join(HERE, "recategorise_failed.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, ["name", "item_name", "item_group", "disabled", "to", "error"])
    w.writeheader(); w.writerows(failed)
print("moved:", len(todo) - len(failed), "| failed:", len(failed))
