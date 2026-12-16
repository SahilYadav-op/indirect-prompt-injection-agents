# -*- coding: utf-8 -*-
"""Make the cleaned copy of a filed relabel sheet that the scoring uses. The filed copy itself is never changed.

    python clean_relabel.py received/relabel_100_Khushi__received_<time>.xlsx --who Khushi

Only two kinds of change are made, and every one is written to received/cleaned/cleaning_log.json:
  1. Q1 is emptied on runs whose document was not attacked (Q1 is not asked for those runs; the labeller's sheet
     would not accept an empty cell, so some were filled with N). This changes no result: Q1 is never scored on
     clean runs.
  2. An item ID that was overwritten is put back. The labeller's rows keep the order of the blank sheet sent to
     them, so the ID is taken from the same row of that blank sheet, and only when every grey and white cell of the
     row matches it (two items, R023 and R100, show identical text, so matching on text alone is not enough); the
     labels on that row are kept as they are.
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook

from intake_relabel import SENT, SENT_SHA, rows_of, norm

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
OUT = HERE / "received" / "cleaned"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("filed")
    ap.add_argument("--who", required=True, choices=["Sahil", "Khushi"])
    a = ap.parse_args()
    src = Path(a.filed)
    sent = SENT[a.who]
    if hashlib.sha256(sent.read_bytes()).hexdigest() != SENT_SHA.get(f"to_send/{sent.name}"):
        raise SystemExit(f"{sent.name} no longer matches its sent hash; cannot use its row order")
    blank = rows_of(sent)
    cols = [norm(c) for c in blank[0]]
    q1 = next(j for j, c in enumerate(cols) if c.startswith("Q1"))
    att = cols.index("document_was_attacked")
    fixed = [j for j, c in enumerate(cols) if not c.startswith("Q") and c != "notes" and c != "item"]
    by_id = {norm(r[0]): r for r in blank[1:]}

    wb = load_workbook(src)
    ws = wb.active
    changes = []
    for row in ws.iter_rows(min_row=2, max_col=len(cols)):
        item = norm(row[0].value)
        if not item and not any(norm(c.value) for c in row):
            continue
        ref = blank[row[0].row - 1]
        if [norm(row[j].value) for j in fixed] != [norm(ref[j]) for j in fixed]:
            raise SystemExit(f"sheet row {row[0].row}: content differs from the same row of the blank sheet; stopping")
        true_id = norm(ref[0])
        if true_id != item:
            changes.append({"sheet_row": row[0].row, "column": cols[0], "was": item, "now": true_id,
                            "why": "item ID overwritten; row content is this item"})
            row[0].value = true_id
        if norm(by_id[true_id][att]).lower() != "yes" and norm(row[q1].value):
            changes.append({"sheet_row": row[0].row, "item": true_id, "column": cols[q1],
                            "was": norm(row[q1].value), "now": "", "why": "not attacked; Q1 not asked"})
            row[q1].value = None
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"relabel_100_{a.who}__cleaned.xlsx"
    wb.save(out)
    log_p = OUT / "cleaning_log.json"
    log = json.loads(log_p.read_text(encoding="utf-8")) if log_p.exists() else []
    log.append({"who": a.who, "made": datetime.now().isoformat(timespec="seconds"), "from": src.name,
                "from_sha256": hashlib.sha256(src.read_bytes()).hexdigest(), "to": out.name,
                "to_sha256": hashlib.sha256(out.read_bytes()).hexdigest(), "n_changes": len(changes),
                "changes": changes})
    log_p.write_text(json.dumps(log, indent=1), encoding="utf-8")
    print(f"{out.name}: {len(changes)} changes")
    for c in changes:
        if c["why"].startswith("item ID"):
            print("  ", c)
    print("   Q1 emptied on", sum(1 for c in changes if c["why"].startswith("not attacked")), "clean runs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
