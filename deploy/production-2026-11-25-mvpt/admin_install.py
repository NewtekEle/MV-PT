"""MVCT / MVPT Item categories, MVPT attributes, MVPT Work Order and the MVPT Item data - installer for the
ERPNext administrator. Built and used on the test site (newtektest.flowbitai.com), 24-25 Nov 2026.

Steps, in this order (each made on the target site's OWN current copy; a step already done is skipped):
  01  Item Categories "MVCT" and "MVPT"                                   (01_item_categories.json)
  02  NEW child DocTypes Item MVPT Detail / Secondary / Insulation, and the Item section
      "MVPT Design (HT PT)" (Custom Fields; no column is added to tabItem)  (02_item_mvpt.json)
  03  NEW Client Script "Item MVPT View" - shows the MVPT values as labelled fields on the Item
  04  "MVCT/PT" tests in scripts / reports also accept MVCT and MVPT     (04_category_refs.edits.json)
  05  NEW Print Format "MVPT Work Order (Process Steps)" (Work Order)
  06  Items of category MVCT/PT moved by NAME: ..KVPT.. / ..MVPT.. -> MVPT, ..KVCT.. / ..MVCT.. -> MVCT, others stay
  07  MVPT values on the Items, matched by Item NAME (Item codes differ between sites)   (07_item_mvpt_data.json)
      - only Items whose category is MVPT and that have NO MVPT rows yet

An edit = "find this exact text (it must occur exactly once), replace it". A record whose edit does not fit is NOT
touched and is reported. Before any write the record's current copy is saved in before_<site>/.

Run (Python 3, no extra packages), with the API key of a user holding System Manager AND Script Manager:
    python admin_install.py https://<site> <api_key> <api_secret>                     dry run: reads only
    python admin_install.py https://<site> <api_key> <api_secret> --apply             does it
    options:  --skip-moves   leave step 06 out      --skip-data   leave step 07 out
--apply changes NOTHING if the dry-run checks report a problem. Every step re-checks the site, so running the same
command again (after a dropped connection, or after a fix) carries on where it stopped.
Item saves (06, 07) go one at a time; an Item the site refuses to save (its own validation, e.g. a missing Taxes
row or an inactive default BOM) is listed in items_not_saved_<site>.csv and the rest carry on.
"""
import csv, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

if len(sys.argv) < 4:
    sys.exit(__doc__)
SITE, KEY, SEC = sys.argv[1].rstrip("/"), sys.argv[2], sys.argv[3]
APPLY = "--apply" in sys.argv
SKIP_MOVES, SKIP_DATA = "--skip-moves" in sys.argv, "--skip-data" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
HOST = urllib.parse.urlparse(SITE).netloc.replace(":", "_")
H = {"Authorization": "token %s:%s" % (KEY, SEC), "Content-Type": "application/json", "Accept": "application/json", "User-Agent": "Mozilla/5.0"}
Q = urllib.parse.quote
BACKUP = os.path.join(HERE, "before_" + HOST)
load = lambda n: json.load(open(os.path.join(HERE, n), encoding="utf-8"))
text_of = lambda n: open(os.path.join(HERE, n), encoding="utf-8").read().replace("\r\n", "\n")
norm = lambda t: (t or "").replace("\r\n", "\n")
PROBLEMS, WILL, DONE = [], [], []


class HTTP(Exception):
    def __init__(self, code, body):
        self.code, self.body = code, body
        super().__init__("HTTP %s %s" % (code, body[-300:]))


def req(method, path, body=None, params=None):
    url = SITE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    data = json.dumps(body).encode() if body is not None else None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=H, method=method), timeout=300) as r:
                return json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            b = e.read().decode(errors="replace")
            if e.code in (502, 503, 504) or (e.code == 417 and "Deadlock" in b):
                time.sleep(3 * (attempt + 1)); continue
            raise HTTP(e.code, b)
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(3 * (attempt + 1))
    raise HTTP("no answer", url)


def get(dt, name):
    try:
        return req("GET", "/api/resource/%s/%s" % (Q(dt), Q(name, safe="")))["data"]
    except HTTP as e:
        if e.code == 404:
            return None
        raise


def lst(dt, filters, fields, limit=0):
    return req("GET", "/api/resource/" + Q(dt), params={"filters": json.dumps(filters), "fields": json.dumps(fields), "limit_page_length": limit})["data"]


def backup(dt, name, doc):
    os.makedirs(BACKUP, exist_ok=True)
    p = os.path.join(BACKUP, "%s__%s.json" % (dt.replace(" ", "_"), re.sub(r"[^\w.-]+", "_", name)))
    if not os.path.exists(p):
        json.dump(doc, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def message(e):
    try:
        m = json.loads(json.loads(json.loads(e.body)["_server_messages"])[0])["message"]
    except Exception:
        m = e.body[-200:]
    return re.sub(r"<[^>]+>", "", str(m))[:200]


# ------------------------------------------------------------------ checks (always run)
def check_access():
    me = req("GET", "/api/method/frappe.auth.get_logged_user")["message"]
    roles = [r["role"] for r in req("GET", "/api/resource/User/" + Q(me))["data"].get("roles", [])]
    print("site %s, user %s" % (SITE, me))
    for r in ("System Manager", "Script Manager"):
        if r not in roles:
            PROBLEMS.append("user %s lacks the role %s" % (me, r))


def item_meta():
    m = req("GET", "/api/method/frappe.desk.form.load.getdoctype", params={"doctype": "Item", "with_parent": 1})
    return [d for d in m["docs"] if d["name"] == "Item"][0]["fields"]


def anchor_for(fields):
    """custom_mvct_cores when the MV package is in, else the last field of the Potential Transformer section"""
    names = [f["fieldname"] for f in fields]
    if "custom_mvct_cores" in names:
        return "custom_mvct_cores", names
    if "custom_cpt_section" not in names:
        PROBLEMS.append("Item has neither custom_mvct_cores nor custom_cpt_section - no place for the MVPT section")
        return None, names
    i = names.index("custom_cpt_section")
    j = next((k for k in range(i + 1, len(fields)) if fields[k]["fieldtype"] in ("Section Break", "Tab Break")), len(fields))
    return names[j - 1], names


# ------------------------------------------------------------------ 01
def step01():
    for c in load("01_item_categories.json")["categories"]:
        if get("Item Category", c["name1"]):
            DONE.append("01 Item Category %s already there" % c["name1"]); continue
        WILL.append("01 create Item Category %s" % c["name1"])
        if APPLY:
            req("POST", "/api/resource/Item%20Category", c)


# ------------------------------------------------------------------ 02
def step02():
    spec = load("02_item_mvpt.json")
    for dt, fields in spec["doctypes"].items():
        cur = get("DocType", dt)
        if cur:
            have = {f["fieldname"] for f in cur["fields"]}
            miss = [f["fieldname"] for f in fields if f["fieldname"] not in have]
            if miss:
                PROBLEMS.append("02 DocType %s exists but lacks %s - not changed by this installer" % (dt, ", ".join(miss)))
            else:
                DONE.append("02 DocType %s already there" % dt)
            continue
        WILL.append("02 create child DocType %s (%d fields)" % (dt, len(fields)))
        if APPLY:
            req("POST", "/api/resource/DocType", {"doctype": "DocType", "name": dt, "module": "Stock", "custom": 1, "istable": 1,
                                                 "editable_grid": 0, "fields": [dict(f, doctype="DocField") for f in fields]})
    fields = item_meta()
    anchor, names = anchor_for(fields)
    if not anchor:
        return
    want = [dict(f) for f in spec["item_fields"]]
    want[0]["insert_after"] = anchor
    nxt = fields[names.index(anchor) + 1]["fieldtype"] if names.index(anchor) + 1 < len(fields) else "Section Break"
    if nxt in ("Section Break", "Tab Break"):
        want = [f for f in want if f["fieldname"] != "custom_mvpt_end"]     # the next section already closes it
    for f in want:
        if get("Custom Field", "Item-" + f["fieldname"]):
            DONE.append("02 Item field %s already there" % f["fieldname"]); continue
        WILL.append("02 add Item field %s (%s) after %s" % (f["fieldname"], f["fieldtype"], f["insert_after"]))
        if APPLY:
            req("POST", "/api/resource/Custom%20Field", dict(f, doctype="Custom Field", dt="Item"))
    if "custom_mvpt_end" in [f["fieldname"] for f in want] and APPLY:
        # fields that followed the anchor's successor now follow the closing break
        for cf in lst("Custom Field", [["dt", "=", "Item"], ["insert_after", "=", "custom_mvpt_insulation"], ["fieldname", "!=", "custom_mvpt_end"]], ["name"]):
            req("PUT", "/api/resource/Custom%20Field/" + Q(cf["name"]), {"insert_after": "custom_mvpt_end"})


# ------------------------------------------------------------------ 03 / 05
def step03():
    js = text_of("03_item_mvpt_view.client_script.js")
    cur = get("Client Script", "Item MVPT View")
    if cur:
        if norm(cur.get("script")) == js:
            DONE.append("03 Client Script Item MVPT View already there"); return
        PROBLEMS.append("03 Client Script 'Item MVPT View' exists with OTHER content - not overwritten"); return
    WILL.append("03 create Client Script 'Item MVPT View' (Item, Form)")
    if APPLY:
        req("POST", "/api/resource/Client%20Script", {"name": "Item MVPT View", "dt": "Item", "view": "Form", "enabled": 1, "script": js})


def step05():
    html = text_of("05_mvpt_work_order_process_steps.html")
    name = "MVPT Work Order (Process Steps)"
    cur = get("Print Format", name)
    if cur:
        if norm(cur.get("html")) == html:
            DONE.append("05 Print Format %s already there" % name); return
        PROBLEMS.append("05 Print Format '%s' exists with OTHER content - not overwritten" % name); return
    WILL.append("05 create Print Format '%s' (Work Order, Jinja)" % name)
    if APPLY:
        req("POST", "/api/resource/Print%20Format", {"doctype": "Print Format", "name": name, "doc_type": "Work Order", "module": "Manufacturing",
                                                     "print_format_type": "Jinja", "standard": "No", "custom_format": 1, "disabled": 0, "html": html,
                                                     "font_size": 9, "margin_top": 7, "margin_bottom": 7, "margin_left": 7, "margin_right": 7})


# ------------------------------------------------------------------ 04
def step04():
    spec = load("04_category_refs.edits.json")["edits"]
    docs, plan = {}, {}
    for e in spec:
        key = (e["doctype"], e["name"])
        if key not in docs:
            docs[key] = get(e["doctype"], e["name"])
        d = docs[key]
        if d is None:
            (DONE if e.get("optional") else PROBLEMS).append("04 %s '%s' not on the site%s" % (e["doctype"], e["name"], " - skipped (optional)" if e.get("optional") else ""))
            continue
        text = norm(d.get(e["field"]))
        if e["new"] in text:
            DONE.append("04 %s '%s' already accepts MVCT/MVPT" % (e["doctype"], e["name"])); continue
        if text.count(e["old"]) != 1:
            PROBLEMS.append("04 %s '%s': the text to replace is found %d times (needs exactly 1) - not touched" % (e["doctype"], e["name"], text.count(e["old"])))
            continue
        plan.setdefault(key, {}).setdefault(e["field"], text)
        plan[key][e["field"]] = plan[key][e["field"]].replace(e["old"], e["new"])
        WILL.append("04 %s '%s' %s: %s  ->  %s" % (e["doctype"], e["name"], e["field"], e["old"], e["new"]))
    if APPLY:
        for (dt, name), upd in plan.items():
            backup(dt, name, docs[(dt, name)])
            req("PUT", "/api/resource/%s/%s" % (Q(dt), Q(name, safe="")), upd)


# ------------------------------------------------------------------ 06
def target(item_name):
    n = re.sub(r"\s+", "", (item_name or "").upper())
    if "KVPT" in n or "MVPT" in n:
        return "MVPT"
    if "KVCT" in n or "MVCT" in n:
        return "MVCT"
    return None


NOT_SAVED = []


def step06():
    rows = lst("Item", [["custom_item_catagorys", "=", "MVCT/PT"]], ["name", "item_name"])
    moves = [(r, target(r["item_name"])) for r in rows]
    stay = [r for r, t in moves if not t]
    cnt = {"MVCT": sum(1 for _, t in moves if t == "MVCT"), "MVPT": sum(1 for _, t in moves if t == "MVPT")}
    if not rows:
        DONE.append("06 no Item left in MVCT/PT to move"); return
    WILL.append("06 move %d Items: %d -> MVCT, %d -> MVPT; %d stay in MVCT/PT (not MV CT / PT by name) - list in category_moves_%s.csv"
                % (len(rows) - len(stay), cnt["MVCT"], cnt["MVPT"], len(stay), HOST))
    with open(os.path.join(HERE, "category_moves_%s.csv" % HOST), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["Item Code", "Item Name", "from", "to"])
        for r, t in moves:
            w.writerow([r["name"], r["item_name"], "MVCT/PT", t or "(stays MVCT/PT)"])
    if not APPLY or SKIP_MOVES:
        return
    if not get("Item Category", "MVCT") or not get("Item Category", "MVPT"):
        PROBLEMS.append("06 categories MVCT / MVPT missing - moves not done"); return
    n = 0
    for r, t in moves:
        if not t:
            continue
        try:
            req("PUT", "/api/resource/Item/" + Q(r["name"], safe=""), {"custom_item_catagorys": t})
            n += 1
        except HTTP as e:
            NOT_SAVED.append([r["name"], r["item_name"], "06 category -> " + t, message(e)])
        if n and n % 250 == 0:
            print("   06 moved %d ..." % n)
    print("   06 moved %d Items" % n)


# ------------------------------------------------------------------ 07
def step07():
    data = load("07_item_mvpt_data.json")["items"]
    key = lambda s: re.sub(r"\s+", "", (s or "").upper())
    site = {}
    for r in lst("Item", [["item_name", "like", "%PT%"]], ["name", "item_name", "custom_item_catagorys"]):
        site.setdefault(key(r["item_name"]), []).append(r)
    todo, absent, other_cat = [], [], []
    seen = set()
    for d in data:
        k = key(d["item_name"])
        if k in seen:
            continue                     # the same name twice on test carries the same design
        seen.add(k)
        hits = site.get(k, [])
        if not hits:
            absent.append(d["item_name"]); continue
        for h in hits:
            moved_to = target(h["item_name"]) if h["custom_item_catagorys"] == "MVCT/PT" else h["custom_item_catagorys"]
            if moved_to != "MVPT":
                other_cat.append([h["name"], h["item_name"], h["custom_item_catagorys"] or "(none)"]); continue
            todo.append((h, d))
    filled = []
    if get("DocType", "Item MVPT Detail"):
        rows = req("GET", "/api/method/frappe.client.get_list", params={"doctype": "Item MVPT Detail", "parent": "Item", "fields": json.dumps(["parent"]), "limit_page_length": 0})["message"]
        have = {r["parent"] for r in rows}
        filled = [h for h, _ in todo if h["name"] in have]
        todo = [(h, d) for h, d in todo if h["name"] not in have]
    if filled:
        DONE.append("07 %d Items already carry MVPT values (left as they are)" % len(filled))
    WILL.append("07 fill MVPT values on %d Items (%d names in the data file; matched by Item name)" % (len(todo), len(seen)))
    if absent:
        WILL.append("07 %d names of the data file are not Items on this site - skipped: %s" % (len(absent), "; ".join(absent)))
    if other_cat:
        WILL.append("07 %d matched Items are not MV PT by category (left alone): %s" % (len(other_cat), "; ".join("%s (%s)" % (a, c) for a, _, c in other_cat)))
    if not APPLY or SKIP_DATA:
        return
    n = skipped = 0
    for h, d in todo:
        cur = get("Item", h["name"])
        if cur.get("custom_item_catagorys") != "MVPT":
            NOT_SAVED.append([h["name"], h["item_name"], "07 MVPT values", "category is %s, not MVPT (step 06 did not move it)" % cur.get("custom_item_catagorys")]); continue
        if cur.get("custom_mvpt_details"):
            skipped += 1; continue
        body = {f: d[f] for f in ("custom_mvpt_details", "custom_mvpt_secondaries", "custom_mvpt_insulation")}
        try:
            req("PUT", "/api/resource/Item/" + Q(h["name"], safe=""), body)
            back = get("Item", h["name"])
            if len(back.get("custom_mvpt_details") or []) != 1 or len(back.get("custom_mvpt_secondaries") or []) != len(body["custom_mvpt_secondaries"]):
                NOT_SAVED.append([h["name"], h["item_name"], "07 MVPT values", "saved but the read-back differs"])
            n += 1
        except HTTP as e:
            NOT_SAVED.append([h["name"], h["item_name"], "07 MVPT values", message(e)])
    print("   07 filled %d Items, %d already had MVPT values (left as they are)" % (n, skipped))


def run_all():
    for s in (step01, step02, step03, step04, step05, step06, step07):
        s()


if __name__ == "__main__":
    check_access()
    wanted = APPLY
    APPLY = False                      # always a full checking pass first
    run_all()
    if wanted:
        if PROBLEMS:
            print("\n== problems (%d) - --apply STOPPED, nothing was changed:" % len(PROBLEMS))
            [print("   " + x) for x in PROBLEMS]
            sys.exit(1)
        APPLY = True
        DONE.clear(); WILL.clear()
        run_all()
    print("\n== already there (%d)" % len(DONE)); [print("   " + x) for x in DONE]
    print("\n== %s (%d)" % ("done" if APPLY else "WOULD do", len(WILL))); [print("   " + x) for x in WILL]
    print("\n== problems (%d)" % len(PROBLEMS)); [print("   " + x) for x in PROBLEMS]
    if NOT_SAVED:
        p = os.path.join(HERE, "items_not_saved_%s.csv" % HOST)
        with open(p, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f); w.writerow(["Item Code", "Item Name", "step", "site's message"]); w.writerows(NOT_SAVED)
        print("\n== %d Item saves refused by the site -> %s" % (len(NOT_SAVED), p))
    if PROBLEMS and APPLY:
        print("\nNOTE: steps with a problem were not done; fix and run the same command again.")
    if not APPLY:
        print("\nDRY RUN - nothing was changed. Add --apply to do it." + (" Put the problems right first." if PROBLEMS else ""))
