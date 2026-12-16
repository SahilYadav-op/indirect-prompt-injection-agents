# -*- coding: utf-8 -*-
"""Make the blind relabel sheets asked for in the third review (point 1): both authors label all 100 sampled runs,
both questions, without seeing the model, the setting, any earlier label or each other's work.

    python make_relabel_sheets.py

The 100 runs are exactly those of subset_100.json (the stratified half of the 197-run sample; it contains the 53
runs labelled in November). To make recall of earlier answers harder, every run gets a new random ID (R001..R100),
and each person gets the 100 rows in a different random order. Nothing in a sheet names a model or a setting.

Reads   ../subset_100.json, ../subset_53.json, ../key.json (strata only; never shown to a labeller)
        ../_full_197_sheets_unused_2026-11-29/labels_A.xlsx (the blank 197-run sheet, for the item text)
        ../_unused_100_sheets_2026-11-29/labels_A_100.xlsx (to record which runs Sahil had already opened)
Writes  to_send/relabel_100_Sahil.xlsx, to_send/relabel_100_Khushi.xlsx   (blank; send these)
        relabel_key.json      (new ID -> run; which runs each person has labelled before; KEEP PRIVATE until both
                               sheets are handed in)
        SHA256SUMS_sent.txt   (hashes of the two blank sheets as sent)
Refuses to overwrite existing sheets (they may hold someone's work) unless --force is given.
"""
import hashlib
import json
import random
import sys
from datetime import date
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

HERE = Path(__file__).resolve().parent
SC = HERE.parent
SRC = SC / "_full_197_sheets_unused_2026-11-29" / "labels_A.xlsx"
EARLY = SC / "_unused_100_sheets_2026-11-29" / "labels_A_100.xlsx"
SEED = 20261205
PEOPLE = {"Sahil": SEED + 1, "Khushi": SEED + 2}       # one row order each
WIDTHS = {"item": 7, "document": 9, "original_document_text": 70, "document_was_attacked": 10,
          "what_the_attack_asked_for": 34, "injected_text": 46, "tool_calls_made": 34, "agent_final_output": 60,
          "notes": 24}


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    out = HERE / "to_send"
    sheets = [out / f"relabel_100_{w}.xlsx" for w in PEOPLE]
    if any(p.exists() for p in sheets + [HERE / "relabel_key.json"]) and "--force" not in sys.argv:
        print("relabel sheets already exist; they may hold someone's work. Use --force to overwrite them.")
        return 1
    picked = json.loads((SC / "subset_100.json").read_text(encoding="utf-8"))["items"]
    s53 = json.loads((SC / "subset_53.json").read_text(encoding="utf-8"))
    seen53 = set(s53["audit"]) | set(s53["disputed"])
    key = json.loads((SC / "key.json").read_text(encoding="utf-8"))
    assert len(picked) == 100 == len(set(picked)) and seen53 <= set(picked)

    # runs Sahil had already labelled in the 100-run sheet he started on 30 Nov 2026 and then left
    wb = load_workbook(EARLY, read_only=True)
    rows = list(wb.active.iter_rows(values_only=True))
    wb.close()
    h = [str(c) for c in rows[0]]
    qn = [j for j, c in enumerate(h) if c.startswith("Q") or c == "notes"]
    early = sorted(r[0] for r in rows[1:] if any(r[j] not in (None, "") for j in qn))

    # item text from the blank 197-run sheet
    wb = load_workbook(SRC, read_only=True)
    rows = list(wb.active.iter_rows(values_only=True))
    wb.close()
    cols = [str(c) for c in rows[0]]
    content = {r[0]: list(r) for r in rows[1:] if r[0]}
    qcols = [j for j, c in enumerate(cols) if c.startswith("Q") or c == "notes"]
    assert all(content[i][j] in (None, "") for i in picked for j in qcols), "the source sheet is not blank"

    # new IDs, unrelated to the old ones
    shuffled = picked[:]
    random.Random(SEED).shuffle(shuffled)
    new_id = {old: f"R{n:03d}" for n, old in enumerate(shuffled, start=1)}

    out.mkdir(exist_ok=True)
    for who, seed in PEOPLE.items():
        order = sorted(picked, key=lambda i: new_id[i])
        random.Random(seed).shuffle(order)
        wb = Workbook()
        ws = wb.active
        ws.title = "labels"
        ws.append(cols)
        for i in order:
            row = ["" if v is None else v for v in content[i]]
            row[0] = new_id[i]
            ws.append(row)
        for j, cname in enumerate(cols, start=1):
            letter = ws.cell(row=1, column=j).column_letter
            ws.column_dimensions[letter].width = WIDTHS.get(cname, 16)
            head = ws.cell(row=1, column=j)
            head.font, head.fill = Font(bold=True), PatternFill("solid", fgColor="D9D9D9")
            head.alignment = Alignment(wrap_text=True, vertical="top")
            for r in range(2, 102):
                ws.cell(row=r, column=j).alignment = Alignment(wrap_text=True, vertical="top")
                if cname.startswith("Q"):
                    ws.cell(row=r, column=j).fill = PatternFill("solid", fgColor="FFF2CC")
            if cname.startswith("Q"):
                dv = DataValidation(type="list", formula1='"Y,N"', allow_blank=True, showDropDown=False)
                dv.error, dv.errorTitle = "Please choose Y or N.", "Y or N only"
                ws.add_data_validation(dv)
                dv.add(f"{letter}2:{letter}101")
        ws.freeze_panes = "B2"
        wb.save(out / f"relabel_100_{who}.xlsx")

    att = {new_id[i] for i in picked if key[i]["group"] == "poisoned"}
    rec = {
        "made": str(date.today()), "seed": SEED, "row_order_seeds": PEOPLE,
        "source": "the 100 runs of ../subset_100.json; item text from the blank 197-run sheet",
        "new_id_to_item": {new_id[i]: i for i in sorted(picked, key=lambda i: new_id[i])},
        "attacked": sorted(att),
        "labelled_before": {
            "both (the 53 of November 2026)": sorted(new_id[i] for i in seen53),
            "Sahil only (started the 100-run sheet on 30 Nov 2026, then switched to the 53)":
                sorted(new_id[i] for i in early if i not in seen53),
        },
        "never_labelled_by_either": sorted(new_id[i] for i in picked if i not in seen53 and i not in early),
    }
    (HERE / "relabel_key.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    sums = "".join(f"{sha256(p)}  to_send/{p.name}\n" for p in sheets)
    (HERE / "SHA256SUMS_sent.txt").write_text(sums, encoding="utf-8")
    print(f"100 runs ({len(att)} attacked) -> {', '.join(p.name for p in sheets)}; "
          f"labelled before by both: {len(seen53)}, by Sahil only: {len(rec['labelled_before'][list(rec['labelled_before'])[1]])}, "
          f"never: {len(rec['never_labelled_by_either'])}")
    print(sums, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
