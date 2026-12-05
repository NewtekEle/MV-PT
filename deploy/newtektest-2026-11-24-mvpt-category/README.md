# MVCT / MVPT categories and MVPT attributes — newtektest, 24 Nov 2026

User's request: split the single Item Category **MVCT/PT** into **MVCT** and **MVPT**, and give MVPT the
yellow-highlighted attributes of `MVPT Attribute.xlsx` (the MV PT design note, tab `AF-11KV-110-V3-110-V3 50 1.0`).

Test only (newtektest.flowbitai.com). Production untouched.

## What was done

1. **Item Categories** `MVCT` (MV Current Transformer) and `MVPT` (MV Potential Transformer) created.
   `MVCT/PT` is kept (not deleted) so old links and the Items left in it keep working.
2. **MVPT attributes** (`install_mvpt.py`) — Item section **MVPT Design (HT PT)** after the MVCT section, shown for
   category MVPT. test's tabItem has no column room, so (like MVCT) the values are in child tables:
   - `custom_mvpt_details` → **Item MVPT Detail** (one row): Specification (HSV, IL, VF, Frequency, Drg. No),
     Primary Voltage; Secondary winding former (Rect Former Dia x2, Length, Winding Length), secondary totals
     (KP/LP/CP/PL wt, copper wt, coil wt, finished OD / length); Compensation winding (turns, SWG, area, layers,
     copper wt); Primary winding (turns Step-1/2/3 + total, SWG, parallel, area, layers, OD after winding,
     finished OD / length, KP/LP/CP/PL wt, copper wt, coil wt); Core (DRG No, Core Type, Window W / H, side limb
     strip length Ls, net areas of central limb / yoke / side limb, mean magnetic length, circumscribing dia,
     core weight); Connection (primary), Mounting Plate, Resin Weight.
   - `custom_mvpt_secondaries` → **Item MVPT Secondary** (one row per Secondary 1..4): voltage, fuse, burden VA,
     simultaneous VA, accuracy class, connection (1a-1n), turns, SWG, parallel conductors, area, layers,
     copper wt, OD.
   - `custom_mvpt_insulation` → **Item MVPT Insulation** (one row per Step-1..9): polyester paper width,
     KP / lami kraft per segment, thickness (mil), 5 mil CP layers.
   - The sheet's "weight of copper" under Primary (A38) is the same cell as "TOTAL Primary Copper Wt." (=J37),
     so it is one field.
   - MVCT section's depends_on now `MVCT` or `MVCT/PT`.
3. **References to "MVCT/PT"** (`update_category_refs.py`, backups in `before/`) now also accept MVCT / MVPT:
   server scripts `mv_dn_from_po_review`, `newtek_backfill_mtc`, `newtek_mtc_on_invoice_submit`; reports
   `Orders Pending at Sub-contractor`, `Monthly Copper Strip Requirement (MV)`, `Monthly Copper Wire Requirement`.
4. **Items moved** (`recategorise.py`, by Item NAME): KVPT / MVPT → MVPT, KVCT / MVCT → MVCT.
   Plan: `recategorise_plan.csv`; failures: `recategorise_failed.csv`.
   31 Items in MVCT/PT are not MV (LT PTs NEPTRC/NEPTTW, RCCT NSD Items, a copper lug, -SC services) — left in
   MVCT/PT for the user to decide (rows with an empty `to` in the plan).

## Result (24 Nov 2026)

MVCT 4,109, MVPT 625 moved. 32 Items could not be saved because of the Item's own validation (nothing to do
with the category): Taxes table empty (10), Default BOM not active (19), variant Attribute table empty (2),
variant attributes locked by submitted transactions (1) — listed in `recategorise_failed.csv`; still MVCT/PT.
`recategorise_plan.csv` has every one of the 4,797 Items with its target (`to`) and current category (`now`).

No Item has MVPT values yet — the fields are empty until designs are filled.
