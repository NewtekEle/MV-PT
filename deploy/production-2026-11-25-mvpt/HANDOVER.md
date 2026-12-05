# MVCT / MVPT categories, MVPT attributes and MVPT Work Order — handover for the ERPNext administrator

Everything here was built and used on **newtektest.flowbitai.com** on 24 and 25 Nov 2026. **Nothing has been written to
production (newtek.flowbitai.com) by us.** The production dry run (read only) is in **`DRY-RUN-PRODUCTION.md`**.

## What it changes, for the users

1. **Two categories replace "MVCT/PT".** Items named ..KVCT.. / ..MVCT.. become **MVCT**, and Items named ..KVPT.. /
   ..MVPT.. become **MVPT**. MVCT/PT is kept, for the 31 Items that are neither (LT PTs NEPTRC / NEPTTW, RCCT NSD Items,
   a copper lug, service Items), until someone decides where they go.
2. **MVPT attributes on the Item.** A new section, "MVPT Design (HT PT)", is shown for category MVPT. It holds the
   yellow-highlighted fields of the MV PT design note (`MVPT Attribute.xlsx`):
   - specification, primary voltage and the secondary ratings (Secondary 1 to 4)
   - secondary former and winding, compensation winding
   - primary winding (step turns, SWG, layers, ODs, weights)
   - inter-segment insulation (Steps 1 to 9)
   - core (window, limb areas, MML, weight), connection, mounting plate and resin

   The values are shown as labelled fields. The three tables that hold them are folded under "MVPT values - edit".
3. **Print Format "MVPT Work Order (Process Steps)"** (Work Order). This is the layout the user chose and marked up on
   25 Nov: core, then secondary winding, primary winding (step by step with its insulation), assembly and casting.
   Each stage has Done By / Date / Sign and empty ACTUAL boxes. Everything is read from the Item.
4. **MVPT values on about 284 production Items.** They were filled on test from the PT design masters on the share
   (`MV DESIGN COSTING\PT DESIGN\11 & 22, 33 KV PT`: the 11 kV ALL MASTER-STD, the 22 kV master, and the 33 kV 50 VA and
   100 VA masters). Turns and wire come from `PT TURN RATIO STD.xlsx` wherever it has a row for the rating. They are
   matched to production Items by **Item name**.
5. **Existing scripts and reports** that test the category "MVCT/PT" also accept MVCT and MVPT, so nothing silently
   drops these Items after the move:
   - MTC: `newtek_backfill_mtc`, `newtek_mtc_on_invoice_submit`
   - Report: Orders Pending at Sub-contractor (MV / LT filter)
   - Reports: Monthly Copper Strip / Wire Requirement

## How to install

Python 3, no extra packages. Use the API key of a user with **System Manager and Script Manager**.

```
python admin_install.py https://newtek.flowbitai.com <api_key> <api_secret>            # dry run - reads only
python admin_install.py https://newtek.flowbitai.com <api_key> <api_secret> --apply    # does it
```

- `--apply` first repeats the whole dry run. If that reports any problem, it changes **nothing** and stops.
- Every step is skipped when it is already done, so running the same command again after a dropped connection carries on
  where it stopped.
- Before a script or report is edited, its current copy is saved in `before_<site>/`.
- **Run it outside working hours.** New Item fields lock tabItem briefly, and the category moves make about 4,750 Item saves.
- Options:
  - `--skip-moves` leaves the category moves (step 06) out.
  - `--skip-data` leaves the MVPT values (step 07) out.
- Items the site refuses to save, because of their own validation (Taxes row, inactive default BOM, variant attributes),
  are listed in `items_not_saved_<site>.csv`. The rest carry on; nothing is forced.

## Files

| File | Step |
|---|---|
| `01_item_categories.json` | 01 categories MVCT, MVPT |
| `02_item_mvpt.json` | 02 three child DocTypes (fields as on test) and the 7 Item Custom Fields. The section's place is worked out on the site: after `custom_mvct_cores` if the MV package is in, else at the end of the Potential Transformer section (`custom_cpt_ins_class` on production today). |
| `03_item_mvpt_view.client_script.js` | 03 Client Script "Item MVPT View" (Item, Form) |
| `04_category_refs.edits.json` | 04 exact text replacements. "optional" = only if the record exists (`mv_dn_from_po_review` and the MVCT section come with the MV package). |
| `05_mvpt_work_order_process_steps.html` | 05 Print Format |
| `07_item_mvpt_data.json` | 07 the MVPT values of 293 test Items, keyed by Item name |
| `admin_install.py` | the installer (`--apply` to write) |
| `DRY-RUN-PRODUCTION.md` | what production has today, step by step, and what `--apply` will do |
| `dry_run_newtektest.txt` | the same installer run on test (everything "already there", 0 problems) |

## With the MV package (production-2026-11-27-mv-all-rev5)

The two packages don't depend on each other, and they can go in either order.

If the MV package goes in **after** this one, its `05_mv_dn_from_po_review.py` still tests `cat == "MVCT/PT"` only. MV CT
lines are still caught by their name (`NE11KV...`), but to be exact, run this installer once more afterwards: step 04
then updates that script and the MVCT section's depends_on (both are "optional" here).

## Undo

- **Scripts and reports:** put back the copies in `before_<site>/`.
- **New records:** delete the Print Format, the Client Script and the 7 `Item-custom_mvpt_*` Custom Fields, then the 3
  DocTypes and the 2 categories.
- **Category moves:** `category_moves_<site>.csv`, written by the dry run, lists every Item with its old and new category.
