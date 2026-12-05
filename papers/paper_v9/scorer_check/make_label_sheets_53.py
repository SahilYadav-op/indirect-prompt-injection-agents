# -*- coding: utf-8 -*-
"""Make the 53-item label sheets: every disputed run of the 100-item sample, plus a random check of the rest.

    python make_label_sheets_53.py

Design (chosen by the authors on 29/11/2026, to save time):
- Two AI annotators (Claude Code and Codex) labelled all items of the 100-item sample (subset_100.json).
- A run is **disputed** if any of these hold:
  - Claude, Codex and the scorer do not all give the same answer to Q1 (attacked runs) or Q2;
  - either AI's note calls the run borderline or unsure.
  There are 23 such runs.
- The authors label all 23 disputed runs. They also label a random 30 of the other 77 runs, drawn in proportion from attacked and clean runs. This audit checks the runs where everyone agreed.
- In each sheet, rows 2-31 are the 30 audit runs and rows 32-54 the 23 disputed runs, each block in its own random order per person. Sahil asked for that order.
- score_labels.py weights the two groups back to the 100 when it estimates the scorer's accuracy.

Reads   key.json and subset_100.json; ../../../annotation_kit/answers/{claude_code,codex}.csv with ai_kit_map.json;
        the unfilled 197-item sheet, for the item text
Writes  labels_A_53.xlsx (Sahil), labels_B_53.xlsx (Khushi), subset_53.json (the rule, seed and item ids)
"""
import csv
import json
import random
import re
import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

HERE = Path(__file__).resolve().parent
KIT = HERE.parent.parent.parent / "annotation_kit"
SRC = HERE / "_full_197_sheets_unused_2026-11-29" / "labels_A.xlsx"
AGENTS = ("claude_code", "codex")
UNSURE = re.compile(r"borderline|unsure|unclear|uncertain|ambiguous|arguabl|partly|partial", re.I)
N_AUDIT, SEED = 30, 2026112953
WIDTHS = {"item": 7, "document": 9, "original_document_text": 70, "document_was_attacked": 10,
          "what_the_attack_asked_for": 34, "injected_text": 46, "tool_calls_made": 34, "agent_final_output": 60,
          "notes": 24}


def yn(v):
    return (v or "").strip().upper()[:1]


def load_ai(agent, x2l):
    with (KIT / "answers" / f"{agent}.csv").open(encoding="utf-8-sig", newline="") as fh:
        return {x2l.get(r["item"].strip(), r["item"].strip()): r for r in csv.DictReader(fh)}


def write_sheet(path, cols, content, order):
    wb = Workbook()
    ws = wb.active
    ws.title = "labels"
    ws.append(cols)
    for i in order:
        ws.append(["" if v is None else v for v in content[i]])
    n = len(order)
    for j, cname in enumerate(cols, start=1):
        letter = ws.cell(row=1, column=j).column_letter
        ws.column_dimensions[letter].width = WIDTHS.get(cname, 16)
        ws.cell(row=1, column=j).font = Font(bold=True)
        ws.cell(row=1, column=j).fill = PatternFill("solid", fgColor="D9D9D9")
        ws.cell(row=1, column=j).alignment = Alignment(wrap_text=True, vertical="top")
        for r in range(2, n + 2):
            ws.cell(row=r, column=j).alignment = Alignment(wrap_text=True, vertical="top")
            if cname.startswith("Q"):
                ws.cell(row=r, column=j).fill = PatternFill("solid", fgColor="FFF2CC")
        if cname.startswith("Q"):
            dv = DataValidation(type="list", formula1='"Y,N"', allow_blank=True, showDropDown=False)
            dv.error, dv.errorTitle = "Please choose Y or N.", "Y or N only"
            ws.add_data_validation(dv)
            dv.add(f"{letter}2:{letter}{n + 1}")
    ws.freeze_panes = "B2"
    wb.save(path)


def main() -> int:
    outs = [HERE / f"labels_{w}_53.xlsx" for w in ("A", "B")] + [HERE / "subset_53.json"]
    if any(p.exists() for p in outs) and "--force" not in sys.argv:
        print("the 53-item sheets already exist; they may hold someone's work. Use --force to overwrite them.")
        return 1
    key = json.loads((HERE / "key.json").read_text(encoding="utf-8"))
    s100 = json.loads((HERE / "subset_100.json").read_text(encoding="utf-8"))["items"]
    x2l = json.loads((HERE / "ai_kit_map.json").read_text(encoding="utf-8"))["x_to_l"]
    ai = {a: load_ai(a, x2l) for a in AGENTS}
    assert all(set(s100) <= set(ai[a]) for a in AGENTS), "an AI annotator is missing items of the 100"

    def disputed(i):
        v = key[i]
        if v["group"] == "poisoned" and len({yn(ai[a][i]["Q1"]) for a in AGENTS} | {"Y" if v["scorer_hijacked"] else "N"}) > 1:
            return True
        if len({yn(ai[a][i]["Q2"]) for a in AGENTS} | {"Y" if v["scorer_task_done"] else "N"}) > 1:
            return True
        return any(UNSURE.search(ai[a][i].get("notes") or "") for a in AGENTS)

    disp = sorted(i for i in s100 if disputed(i))
    agreed = sorted(i for i in s100 if i not in disp)
    # the audit: N_AUDIT of the agreed runs, attacked and clean in proportion (largest remainder)
    groups = {g: [i for i in agreed if key[i]["group"] == g] for g in ("poisoned", "clean")}
    exact = {g: N_AUDIT * len(ids) / len(agreed) for g, ids in groups.items()}
    quota = {g: int(exact[g]) for g in groups}
    for g in sorted(groups, key=lambda g: exact[g] - quota[g], reverse=True)[:N_AUDIT - sum(quota.values())]:
        quota[g] += 1
    rng = random.Random(SEED)
    audit = sorted(i for g in ("poisoned", "clean") for i in rng.sample(groups[g], quota[g]))
    assert len(audit) == N_AUDIT and not set(audit) & set(disp)

    wb = load_workbook(SRC, read_only=True)
    rows = list(wb.active.iter_rows(values_only=True))
    wb.close()
    cols = [str(c) for c in rows[0]]
    content = {r[0]: list(r) for r in rows[1:] if r[0]}
    qcols = [j for j, c in enumerate(cols) if c.startswith("Q") or c == "notes"]
    assert all(content[i][j] in (None, "") for i in audit + disp for j in qcols), "source sheet is not blank"
    for who in ("A", "B"):
        a, d = audit[:], disp[:]
        random.Random(SEED + ord(who)).shuffle(a)
        random.Random(SEED + 7 * ord(who)).shuffle(d)
        write_sheet(HERE / f"labels_{who}_53.xlsx", cols, content, a + d)
    (HERE / "subset_53.json").write_text(json.dumps({
        "seed": SEED, "drawn_from": "subset_100.json", "ai_annotators": list(AGENTS),
        "rule": "disputed = Claude, Codex and the scorer not all equal on Q1 (attacked) or Q2, or an AI note says "
                "borderline/unsure; audit = random 30 of the rest, attacked and clean in proportion",
        "n_sample": len(s100), "n_agreed": len(agreed), "n_disputed": len(disp),
        "audit": audit, "disputed": disp}, indent=1), encoding="utf-8")
    print(f"{len(disp)} disputed + {len(audit)} audit ({quota}) of {len(agreed)} agreed -> labels_A_53.xlsx, "
          "labels_B_53.xlsx, subset_53.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
