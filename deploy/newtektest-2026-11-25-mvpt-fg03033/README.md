# MVPT test fill FG03033 + MVPT Work Order formats — newtektest, 25 Nov 2026

User: fill FG03033's MVPT attributes from `11KV PT attribute fill test-FG03033.xlsx` (test sheet), taking only the
secondary turns + wire and the primary turns + wire from `PT TURN RATIO STD.xlsx`; then give 2-3 Work Order
formats to choose from.

## Fill (`fill_item_mvpt.py FG03033 "11KV PT attribute fill test-FG03033.xlsx"`)

- FG03033 = NE11KVPTAF148 11KV/V3/110/V3/110/V3 25-25VA CL0.5/3P (category MVPT).
- Turn-ratio row: tab `11-KV`, row 35 = 11KV/V3/110/V3/110/V3 **30VA** 0.5/3P - the table has no 25 VA row, so
  the next higher VA with the same ratio and class is used. SEC 1 16 SWG x 120 T, SEC 2 18 SWG x 120 T,
  PRI 36 SWG x 11935 T - the same as the design sheet.
- Primary step turns (5000 / 4000 / 2935) stay as the design sheet has them; the script flags it when the turn
  table's total differs from their sum.
- Written: 1 detail row, 2 secondaries, 3 insulation steps. Plan: `FG03033_mvpt_plan.json`.

## Work Order formats (`install_formats.py install`, sources in `formats/`)

All read the Item's MVPT section; the order gives party, P.O, SO, dates, workstation, qty, serial numbers.
ACTUAL boxes are empty for the shop floor.

| Print Format | Layout |
|---|---|
| MVPT Work Order | A - the design sheet's own order, one column |
| MVPT Work Order (Two Column) | B - compact: secondary / primary side by side, insulation + assembly / core side by side |
| MVPT Work Order (Process Steps) | C - shop-floor order: 1 Core, 2 Secondary, 3 Primary (step turns with their insulation), 4 Assembly and casting; Done By / Date / Sign per stage |

Preview order: WF-13058 (FG03033, Zeus Electricals, completed - nothing changed on it). Rendered HTML in `previews/`.
Built copies in `site_install/mvpt_work_order*.print_format.html`. Production untouched.

## 8 Dec 2026: printable from the Design Note too
Print Format **"MVPT Work Order (Design Note)"** (DocType Design Note) = the chosen Process Steps layout. The shared
template (`formats/common.jinja`) now works on both: on a Design Note the Item is its Linked Item, and the order is found
as the PT job card does it (the note's SO No, else its Customer PO Review's SO No, else the one submitted SO with the
note's P.O No holding the Item; JC / qty / workstation from that order's Work Orders when the note has none). A note
without a Linked Item prints a one-line message. Preview: unsaved note {finished_item FG03033, po_no ZE073/26-27} ->
SO-26-04716 / WF-13058, identical to the Work Order print except date and Prepared By. Test only.
