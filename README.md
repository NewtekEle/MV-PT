# MV-PT — MVCT / MVPT categories, MVPT attributes and MVPT Work Order (ERPNext)

Code for the MV potential transformer (HT PT) work on the Newtek ERPNext site, built on the test site
(newtektest.flowbitai.com) on 24–25 Nov 2026.

| Folder | What it is |
|---|---|
| `deploy/newtektest-2026-11-24-mvpt-category/` | Split Item Category **MVCT/PT** into **MVCT** and **MVPT** (by Item name); MVPT child DocTypes and the Item section "MVPT Design (HT PT)"; scripts / reports that tested "MVCT/PT" also accept MVCT and MVPT; form view of the MVPT values |
| `deploy/newtektest-2026-11-25-mvpt-fg03033/` | First fill (FG03033) from a PT design sheet with turns + wire from `PT TURN RATIO STD.xlsx`; the three MVPT Work Order layouts (`formats/`, `install_formats.py`); the 11 kV fill list and fill |
| `deploy/newtektest-2026-11-25-mvpt-masters/` | Fill MVPT Items from the PT master workbooks (`pt_master.py` reads every design tab by its labels; `fill_from_masters.py` matches kV + secondary voltages + VA + class, turns + wire from the turn-ratio table) |
| `deploy/production-2026-11-25-mvpt/` | **Production handover** for the administrator: `admin_install.py` (dry run by default, `--apply` to write), payloads, `HANDOVER.md`, `DRY-RUN-PRODUCTION.md` |
| `site_install/` | The Client Script "Item MVPT View", the three MVPT Work Order print formats (the chosen one is **Process Steps**) and the same layout for the Design Note, **MVPT Work Order (Design Note)** |
| `deploy/newtektest-2026-11-14-mvct-po1321/ntk.py` | Small API helper the test-site scripts import |

The test-site scripts read the site and API key from the environment variables `NEWTEK_SITE`, `NEWTEK_API_KEY`,
`NEWTEK_API_SECRET`, and refuse to run against any site whose name lacks "newtektest". The PT design workbooks, result
spreadsheets, logs and site backups are not in the repository (see `.gitignore`); the scripts expect the workbooks next
to them.
