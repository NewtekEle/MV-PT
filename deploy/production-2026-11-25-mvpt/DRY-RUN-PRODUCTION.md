# Dry run on production (newtek.flowbitai.com) — 25 Nov 2026

**Read only.** Done in a signed-in browser session as `technical2`, who has Item Manager,
Script Manager and Stock Manager but not System Manager. No API key for production is held here. Every check was a GET
request or the desk's own form metadata. **Nothing was written to production.**

The administrator's own run of `python admin_install.py https://newtek.flowbitai.com <key> <secret>`, without
`--apply`, repeats all of this with System Manager rights and also confirms the 3 points marked *(admin run)*.

| Step | What production has today | What `--apply` will do |
|---|---|---|
| 01 Item Categories | `MVCT/PT` exists. **`MVCT` and `MVPT` do not.** | creates `MVCT` and `MVPT`; `MVCT/PT` stays |
| 02 Child DocTypes | Item MVPT Detail / Secondary / Insulation: technical2 gets 403, so they can't be confirmed. The Item has none of their table fields, so they are not in use. *(admin run)* | creates the 3 child DocTypes |
| 02 Item fields | Item has 314 fields, with **no** `custom_mvpt_*` and **no** `custom_mvct_*`, because the MV package is not on production. The Potential Transformer section (`custom_cpt_section`) runs to `custom_cpt_ins_class`, and a Section Break (`section_break_11`, "Description") follows. | adds the section **"MVPT Design (HT PT)"** right after `custom_cpt_ins_class`, plus its HTML view, a folded edit section and the 3 tables. No closing break is needed because the next section already starts there. No column is added to tabItem. |
| 03 Client Script "Item MVPT View" | the Item form script has no MVPT code; the record itself can't be read as technical2 *(admin run)* | creates it |
| 04 `newtek_backfill_mtc` | the text to replace is there **exactly once** | adds MVCT, MVPT to `ct_always_manual` |
| 04 `newtek_mtc_on_invoice_submit` (disabled) | the text is there **exactly once** | the same (it stays disabled) |
| 04 Report Orders Pending at Sub-contractor | both texts are there **exactly once** each | MV filter `IN (...)` and LT filter `NOT IN (...)` both take MVCT, MVPT |
| 04 Report Monthly Copper Strip Requirement (MV) | the text is there **exactly once** | `MV_CATEGORIES` takes MVCT, MVPT |
| 04 Report Monthly Copper Wire Requirement | the text is there **exactly once** | the same |
| 04 `mv_dn_from_po_review`, Item-custom_mvct_section | **not on production** (they come with the MV package) | skipped (optional) |
| 05 Print Format "MVPT Work Order (Process Steps)" | none named MVPT%; the Work Order, Sales Order and Item fields the format reads are all there (`custom_customer_name`, `custom_cust_name`, `custom_customers_po_no`, `custom_workstation`, SO `custom_production_date`, SO Item `custom_item_remark`, Item model/ratio/burden/class). `special_instruction` is not on the Work Order, and the format reads it with `doc.get`, so that is safe. *(admin run confirms the name)* | creates it |
| 06 Category moves | **4,778** Items in MVCT/PT: **4,128 → MVCT**, **619 → MVPT**, **31 stay** (not MV CT / PT by name, the same 31 as on test) | moves them one by one; any Item the site refuses to save is listed in `items_not_saved_newtek.flowbitai.com.csv` |
| 07 MVPT values | the data file has 293 test Items under 267 distinct names. On production **265 names match 288 Items** (243 names match one Item, 22 match several). **2 names are not on production** (`NE11KVPTAF148 11KV/V3/110/V3/110/V3 50-100VA CL0.2/3P`, `NE33KVPTA235 33KV/V3/110/V3/110/V3/110/3 15-15-15VA CL0.2/3P/3P`). **4 matched Items are not MVCT/PT** (3 have no category, 1 is Resin Cast) and are left alone. | fills about **284 Items** (288 minus those 4) that are MVPT after step 06 and have no MVPT values yet |

## Same installer, run on test (where everything is already in)

`dry_run_newtektest.txt` shows the result: all 20 structural steps are "already there", 0 problems, and 293 Items "already
carry MVPT values". That proves the skip logic, so a re-run on production after a drop is safe.

## Expect on production

- **Item saves refused by the site.** On test, 32 of 4,766 category moves failed on the Item's own validation:
  - empty Taxes table (10)
  - inactive default BOM (19)
  - empty variant attribute table (2)
  - variant attributes locked by transactions (1)

  Production was known on 31 Oct to have 154 Items that can't be saved because of a mandatory taxes row. These are
  listed, not forced. The administrator decides whether to fix the Items or set the category directly.
- **Run it outside working hours.** Step 02 adds Custom Fields to Item, which locks tabItem briefly; on 22 Oct a field
  deploy caused lock waits. Steps 06 and 07 make about 5,000 Item saves. Run time on test was about 25 minutes for the
  moves plus about 10 minutes for the values.
