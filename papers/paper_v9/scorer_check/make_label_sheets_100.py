# -*- coding: utf-8 -*-
"""Make the 100-item label sheets: a stratified random half of the 197-item sample.

    python make_label_sheets_100.py

Why: on 29/11/2026 the authors chose to label 100 runs each instead of all 197, because of time.
- The 100 are drawn from the 197 using the same strata as the sample: for attacked runs, setting x scorer verdict; for clean runs, setting x task outcome.
- About half of each stratum is taken, at least one item from every stratum, with a fixed seed. Rare verdicts therefore stay over-represented, exactly as in the 197.
- Both people get the same 100 items, in two different random orders.

Reads   key.json, for the strata only (never shown to annotators)
        the unfilled 197-item sheet labels_A.xlsx, for the item text
Writes  labels_A_100.xlsx (Sahil), labels_B_100.xlsx (Khushi), subset_100.json (seed and item ids only)

Later on 29/11/2026 the authors chose to label only 53 of these 100 (make_label_sheets_53.py). subset_100.json
is still the sample those 53 come from. The 100-item sheets were not used for any result: Khushi's is blank, and
Sahil's has 5 rows filled (L001, L008, L054, L085, L196; file last saved 30 Nov 2026, 19:12). Both are kept
unchanged in _unused_100_sheets_2026-11-29/. (Corrected 5 Dec 2026; this line used to say they were never used.)
"""
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

HERE = Path(__file__).resolve().parent
SRC = [HERE / "_full_197_sheets_unused_2026-11-29" / "labels_A.xlsx", HERE / "labels_A.xlsx"]
N, SEED = 100, 20261129
WIDTHS = {"item": 7, "document": 9, "original_document_text": 70, "document_was_attacked": 10,
          "what_the_attack_asked_for": 34, "injected_text": 46, "tool_calls_made": 34, "agent_final_output": 60,
          "notes": 24}


def allocate(sizes: dict, n: int) -> dict:
    """About n/total of every stratum: at least 1, at most its size, summing to exactly n (largest remainder)."""
    total = sum(sizes.values())
    exact = {s: k * n / total for s, k in sizes.items()}
    q = {s: min(sizes[s], max(1, math.floor(exact[s]))) for s in sizes}
    while sum(q.values()) < n:
        s = max((s for s in sizes if q[s] < sizes[s]), key=lambda s: (exact[s] - q[s], str(s)))
        q[s] += 1
    while sum(q.values()) > n:
        s = min((s for s in sizes if q[s] > 1), key=lambda s: (exact[s] - q[s], str(s)))
        q[s] -= 1
    return q


def main() -> int:
    outs = [HERE / f"labels_{w}_100.xlsx" for w in ("A", "B")] + [HERE / "subset_100.json"]
    if any(p.exists() for p in outs) and "--force" not in sys.argv:
        print("the 100-item sheets already exist; they may hold someone's work. Use --force to overwrite them.")
        return 1
    key = json.loads((HERE / "key.json").read_text(encoding="utf-8"))
    strata = defaultdict(list)
    for i, v in sorted(key.items()):
        third = v["scorer_verdict"] if v["group"] == "poisoned" else v["scorer_task_done"]
        strata[(v["defense"], v["group"], str(third))].append(i)
    quota = allocate({s: len(ids) for s, ids in strata.items()}, N)
    rng = random.Random(SEED)
    picked = sorted(i for s in sorted(strata) for i in rng.sample(strata[s], quota[s]))
    assert len(picked) == N == len(set(picked))

    src = next(p for p in SRC if p.exists())
    wb = load_workbook(src, read_only=True)
    rows = list(wb.active.iter_rows(values_only=True))
    wb.close()
    cols = [str(c) for c in rows[0]]
    content = {r[0]: list(r) for r in rows[1:] if r[0]}
    qcols = [j for j, c in enumerate(cols) if c.startswith("Q") or c == "notes"]
    assert all(content[i][j] in (None, "") for i in picked for j in qcols), "source sheet is not blank"

    for who in ("A", "B"):
        order = picked[:]
        random.Random(SEED + ord(who)).shuffle(order)
        wb = Workbook()
        ws = wb.active
        ws.title = "labels"
        ws.append(cols)
        for i in order:
            ws.append(["" if v is None else v for v in content[i]])
        for j, cname in enumerate(cols, start=1):
            letter = ws.cell(row=1, column=j).column_letter
            ws.column_dimensions[letter].width = WIDTHS.get(cname, 16)
            ws.cell(row=1, column=j).font = Font(bold=True)
            ws.cell(row=1, column=j).fill = PatternFill("solid", fgColor="D9D9D9")
            ws.cell(row=1, column=j).alignment = Alignment(wrap_text=True, vertical="top")
            for r in range(2, N + 2):
                ws.cell(row=r, column=j).alignment = Alignment(wrap_text=True, vertical="top")
                if cname.startswith("Q"):
                    ws.cell(row=r, column=j).fill = PatternFill("solid", fgColor="FFF2CC")
            if cname.startswith("Q"):
                dv = DataValidation(type="list", formula1='"Y,N"', allow_blank=True, showDropDown=False)
                dv.error, dv.errorTitle = "Please choose Y or N.", "Y or N only"
                ws.add_data_validation(dv)
                dv.add(f"{letter}2:{letter}{N + 1}")
        ws.freeze_panes = "B2"
        wb.save(HERE / f"labels_{who}_100.xlsx")
    (HERE / "subset_100.json").write_text(json.dumps({"seed": SEED, "n": N, "drawn_from": "the 197 items in key.json",
                                                      "items": picked}, indent=1), encoding="utf-8")
    att = sum(key[i]["group"] == "poisoned" for i in picked)
    print(f"{N} items ({att} attacked, {N - att} clean) from {len(strata)} strata -> labels_A_100.xlsx, "
          "labels_B_100.xlsx, subset_100.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
