"""MVPT Work Order print formats - three layouts for the user to choose from (test only, 25 Nov 2026).

    python install_formats.py build             # write site_install/mvpt_work_order*.print_format.html
    python install_formats.py install           # build + create / update the Print Formats on test
    python install_formats.py preview WF-13058  # render each format for that order -> previews/*.html

Each format = formats/common.jinja (data + header + signatures) + its layout file.
"""
import json, os, sys, urllib.error
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "newtektest-2026-11-14-mvct-po1321"))
from ntk import call, S
if "newtektest" not in S:
    raise SystemExit("refusing: newtektest only, not %s" % S)
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
FORMATS = [
    ("MVPT Work Order", "a_sheet.jinja", "mvpt_work_order.print_format.html"),
    ("MVPT Work Order (Two Column)", "b_two_column.jinja", "mvpt_work_order_two_column.print_format.html"),
    ("MVPT Work Order (Process Steps)", "c_process.jinja", "mvpt_work_order_process_steps.print_format.html"),
    # the chosen layout, printable from the Design Note too (8 Dec 2026)
    ("MVPT Work Order (Design Note)", "c_process.jinja", "mvpt_work_order_design_note.print_format.html"),
]
DOCTYPE = {"MVPT Work Order (Design Note)": "Design Note"}


def build():
    common = open(os.path.join(HERE, "formats", "common.jinja"), encoding="utf-8").read()
    out = []
    for name, src, dst in FORMATS:
        body = open(os.path.join(HERE, "formats", src), encoding="utf-8").read()
        html = "{#- Print Format | DocType: %s | Name: %s | Custom HTML (Jinja) - built by deploy/newtektest-2026-11-25-mvpt-fg03033/install_formats.py -#}\n" % (DOCTYPE.get(name, "Work Order"), name) + common + "\n" + body
        p = os.path.join(REPO, "site_install", dst)
        open(p, "w", encoding="utf-8", newline="\n").write(html)
        out.append((name, html))
        print("built", p)
    return out


def install():
    for name, html in build():
        try:
            call("/api/resource/Print Format/" + name)
            call("/api/resource/Print Format/" + name, data={"html": html}, method="PUT")
            print("updated", name)
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
            call("/api/resource/Print Format", data={
                "doctype": "Print Format", "name": name, "doc_type": DOCTYPE.get(name, "Work Order"), "module": "Manufacturing",
                "print_format_type": "Jinja", "standard": "No", "custom_format": 1, "disabled": 0, "html": html,
                "font_size": 9, "margin_top": 7, "margin_bottom": 7, "margin_left": 7, "margin_right": 7})
            print("created", name)


def preview(wo, dn=None):
    os.makedirs(os.path.join(HERE, "previews"), exist_ok=True)
    for name, _, _ in FORMATS:
        dt = DOCTYPE.get(name, "Work Order")
        if dt == "Design Note" and not dn:
            continue
        r = call("/api/method/frappe.www.printview.get_html_and_style",
                 {"doc": dt, "name": dn if dt == "Design Note" else wo, "print_format": name, "no_letterhead": 1})["message"]
        page = "<!doctype html><html><head><meta charset='utf-8'><style>%s body{background:#fff;padding:16px;max-width:820px;margin:auto} @page{size:A4;margin:7mm} @media print{body{padding:0;max-width:none}}</style></head><body>%s</body></html>" % (r.get("style") or "", r["html"])
        p = os.path.join(HERE, "previews", "%s_%s.html" % (dn if dt == "Design Note" else wo, name.replace(" ", "_").replace("(", "").replace(")", "")))
        open(p, "w", encoding="utf-8").write(page)
        print("preview", p, len(page))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "build"
    {"build": build, "install": install}.get(what, lambda: preview(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None))()
