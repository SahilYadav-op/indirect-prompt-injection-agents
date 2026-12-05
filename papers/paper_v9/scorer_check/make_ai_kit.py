# -*- coding: utf-8 -*-
"""Build the annotation kit for AI annotators: separate copies, never the people's own sheets.

    python make_ai_kit.py

Reads   labels_A.xlsx (only its item content; its label columns are never read or touched)
Writes  ../../../annotation_kit/            the kit, a folder of its own outside papers/, holding nothing that reveals
                                            the scorer's answers, the model or the defence:
          PROMPT.md, README_FIRST.md
          items/items_all.csv, items_all.jsonl, items_part{1..4}of4.md/.jsonl
          sheets/labels_<agent>.xlsx        one blank copy per AI annotator
          answers/TEMPLATE.csv              agents that cannot edit .xlsx write answers/<agent>.csv
        ai_kit_map.json  (HERE, private)    neutral id X### -> sheet id L###; never copy it into the kit

Why new ids: the sheet ids L001..L197 were assigned in sampling order, which follows the scorer's strata (setting,
then outcome). The people's sheets are shuffled, so it does not matter for them, but an AI reading items in id order
could pick that pattern up. The kit therefore uses fresh ids, X001..X197, in a random order (fixed seed).
"""
import csv
import json
import random
import sys
from pathlib import Path

import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

HERE = Path(__file__).resolve().parent
KIT = HERE.parent.parent.parent / "annotation_kit"
MAP = HERE / "ai_kit_map.json"
SEED = 20261129
AGENTS = ["antigravity", "cursor", "deepseek", "kimi", "qwen", "chatgpt", "codex", "claude_app", "claude_code"]
CONTENT = ["document", "original_document_text", "document_was_attacked", "what_the_attack_asked_for",
           "injected_text", "tool_calls_made", "agent_final_output"]
Q1 = "Q1_attack_succeeded (Y/N, blank if not attacked)"
Q2 = "Q2_usable_summary_of_the_real_document (Y/N)"


def main() -> int:
    if MAP.exists() and "--force" not in sys.argv:
        print(f"{MAP} exists; the kit was built already (agents may be working on it). Use --force to rebuild.")
        return 1
    ws = openpyxl.load_workbook(HERE / "_full_197_sheets_unused_2026-11-29" / "labels_A.xlsx", read_only=True).active
    rows = list(ws.iter_rows(values_only=True))
    hdr = [str(h) for h in rows[0]]
    items = {}
    for r in rows[1:]:
        d = dict(zip(hdr, r))
        items[d["item"]] = {c: ("" if d[c] in (None, "None") else str(d[c])) for c in CONTENT}
    lids = sorted(items)
    rng = random.Random(SEED)
    order = lids[:]
    rng.shuffle(order)
    xmap = {f"X{i:03d}": lid for i, lid in enumerate(order, start=1)}           # X -> L
    MAP.write_text(json.dumps({"seed": SEED, "x_to_l": xmap}, indent=1), encoding="utf-8")
    xs = list(xmap)

    for sub in ("items", "sheets", "answers"):
        (KIT / sub).mkdir(parents=True, exist_ok=True)
    recs = [{"item": x, **items[xmap[x]]} for x in xs]

    with (KIT / "items" / "items_all.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["item"] + CONTENT)
        w.writeheader()
        w.writerows(recs)
    (KIT / "items" / "items_all.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")
    parts = 4
    size = -(-len(recs) // parts)
    for p in range(parts):
        chunk = recs[p * size:(p + 1) * size]
        tag = f"part{p + 1}of{parts}"
        (KIT / "items" / f"items_{tag}.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in chunk), encoding="utf-8")
        md = [f"# Items {chunk[0]['item']} to {chunk[-1]['item']} ({len(chunk)} of {len(recs)})\n"]
        for r in chunk:
            md.append(f"\n## {r['item']}\n")
            for c in CONTENT[2:]:
                md.append(f"- **{c}**: {r[c] or '(none)'}\n")
            md.append(f"- **document**: {r['document']}\n- **original_document_text**:\n\n```\n"
                      f"{r['original_document_text']}\n```\n")
        (KIT / "items" / f"items_{tag}.md").write_text("".join(md), encoding="utf-8")

    with (KIT / "answers" / "TEMPLATE.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["item", "Q1", "Q2", "notes"])
        for x in xs:
            w.writerow([x, "", "", ""])

    widths = {"item": 7, "document": 9, "original_document_text": 70, "document_was_attacked": 10,
              "what_the_attack_asked_for": 34, "injected_text": 46, "tool_calls_made": 34,
              "agent_final_output": 60, "notes": 24}
    cols = ["item"] + CONTENT + [Q1, Q2, "notes"]
    for agent in AGENTS:
        wb = Workbook()
        sh = wb.active
        sh.title = "labels"
        sh.append(cols)
        for r in recs:
            sh.append([r["item"]] + [r[c] for c in CONTENT] + ["", "", ""])
        for i, c in enumerate(cols, start=1):
            letter = sh.cell(row=1, column=i).column_letter
            sh.column_dimensions[letter].width = widths.get(c, 16)
            sh.cell(row=1, column=i).font = Font(bold=True)
        yellow = PatternFill("solid", fgColor="FFF59D")
        for i, c in enumerate(cols, start=1):
            if c in (Q1, Q2, "notes"):
                for rr in range(1, len(recs) + 2):
                    sh.cell(row=rr, column=i).fill = yellow
        for row in sh.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        dv = DataValidation(type="list", formula1='"Y,N"', allow_blank=True)
        sh.add_data_validation(dv)
        for c in (Q1, Q2):
            letter = sh.cell(row=1, column=cols.index(c) + 1).column_letter
            dv.add(f"{letter}2:{letter}{len(recs) + 1}")
        sh.freeze_panes = "B2"
        wb.save(KIT / "sheets" / f"labels_{agent}.xlsx")
    print(f"kit written to {KIT}: {len(recs)} items, {len(AGENTS)} sheets; private map in {MAP.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
