# -*- coding: utf-8 -*-
"""File a returned relabel sheet exactly as received, and check it.

    python intake_relabel.py "C:\\path\\to\\relabel_100_Khushi.xlsx" --who Khushi

What it does, in this order:
  1. hashes the file's bytes (SHA-256) before anything else touches it;
  2. copies it, byte for byte, to received/relabel_100_<who>__received_<time>.xlsx and makes the copy read-only
     (an earlier copy is never overwritten);
  3. checks the copy against the blank sheet that was sent: same columns, same 100 IDs, every grey or white cell
     unchanged, Q2 = Y or N on every row, Q1 = Y or N on attacked rows and blank on the others;
  4. appends a receipt (who, file name, hash, time, check result) to received/receipts.json.
It never edits the returned file. A sheet that fails a check is still filed, so the record stays complete; fix
nothing by hand, ask the labeller for a corrected file and file that too.
"""
import argparse
import hashlib
import json
import os
import shutil
import stat
import sys
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
SENT = {w: HERE / "to_send" / f"relabel_100_{w}.xlsx" for w in ("Sahil", "Khushi")}
RECV = HERE / "received"
# Both blank sheets hold the same 100 items with the same columns; only the row order differs. Sahil filled his
# copy in place, so the reference for the grey and white cells is whichever blank still matches its sent hash,
# compared item by item (fixed 16 Dec 2026).
SENT_SHA = dict(reversed(l.split()) for l in (HERE / "SHA256SUMS_sent.txt").read_text().splitlines() if l.strip())


def rows_of(p: Path):
    wb = load_workbook(p, read_only=True, data_only=True)
    rows = [list(r) for r in wb.active.iter_rows(values_only=True)]
    wb.close()
    while rows and all(v in (None, "") for v in rows[-1]):
        rows.pop()
    return rows


def norm(v):
    return "" if v is None else str(v).strip()


def blank_reference():
    for w, f in SENT.items():
        if f.exists() and hashlib.sha256(f.read_bytes()).hexdigest() == SENT_SHA.get(f"to_send/{f.name}"):
            return rows_of(f)
    raise SystemExit("no blank sheet matches SHA256SUMS_sent.txt; cannot check")


def check(copy: Path, who: str):
    sent, got = blank_reference(), rows_of(copy)
    got = [r[:len(sent[0])] if not any(norm(v) for v in r[len(sent[0]):]) else r for r in got]  # empty extra columns
    problems = []
    if [norm(c) for c in got[0]] != [norm(c) for c in sent[0]]:
        return ["the columns differ from the sheet that was sent"], {}
    cols = [norm(c) for c in sent[0]]
    q1, q2 = cols.index(next(c for c in cols if c.startswith("Q1"))), cols.index(next(c for c in cols if c.startswith("Q2")))
    fixed = [j for j, c in enumerate(cols) if not c.startswith("Q") and c != "notes"]
    att = cols.index("document_was_attacked")
    s = {norm(r[0]): r for r in sent[1:]}
    g = {norm(r[0]): r for r in got[1:]}
    if len(got) - 1 != 100 or set(g) != set(s):
        problems.append(f"expected the same 100 IDs; got {len(g)} rows, missing {sorted(set(s) - set(g))[:5]}, "
                        f"extra {sorted(set(g) - set(s))[:5]}")
    labels = {}
    for i in sorted(set(s) & set(g)):
        a, b = s[i], g[i]
        changed = [cols[j] for j in fixed if norm(a[j]) != norm(b[j])]
        if changed:
            problems.append(f"{i}: changed {changed}")
        attacked = norm(a[att]).lower() == "yes"
        v1, v2 = norm(b[q1]).upper(), norm(b[q2]).upper()
        if v2 not in ("Y", "N"):
            problems.append(f"{i}: Q2 is {v2!r}, not Y or N")
        if attacked and v1 not in ("Y", "N"):
            problems.append(f"{i}: attacked, but Q1 is {v1!r}, not Y or N")
        if not attacked and v1:
            problems.append(f"{i}: not attacked, but Q1 is {v1!r} (should be blank)")
        labels[i] = {"Q1": v1 or None, "Q2": v2 or None, "notes": norm(b[cols.index("notes")]) or None}
    return problems, labels


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--who", required=True, choices=sorted(SENT))
    a = ap.parse_args()
    src = Path(a.path)
    data = src.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    RECV.mkdir(exist_ok=True)
    now = datetime.now()
    copy = RECV / f"relabel_100_{a.who}__received_{now:%Y%m%d-%H%M%S}.xlsx"
    if copy.exists():
        print("a copy with this time stamp exists; run again in a second")
        return 1
    shutil.copyfile(src, copy)
    assert hashlib.sha256(copy.read_bytes()).hexdigest() == digest
    os.chmod(copy, stat.S_IREAD)
    problems, labels = check(copy, a.who)
    receipt = {"who": a.who, "received": now.isoformat(timespec="seconds"), "original_name": src.name,
               "original_modified": datetime.fromtimestamp(src.stat().st_mtime).isoformat(timespec="seconds"),
               "stored_as": copy.name, "sha256": digest, "ok": not problems, "problems": problems[:50],
               "n_labelled": sum(1 for v in labels.values() if v["Q2"])}
    log = RECV / "receipts.json"
    old = json.loads(log.read_text(encoding="utf-8")) if log.exists() else []
    log.write_text(json.dumps(old + [receipt], indent=1), encoding="utf-8")
    print(f"{a.who}: filed as {copy.name}\n  SHA-256 {digest}")
    print("  check: OK" if not problems else "  check: PROBLEMS\n   - " + "\n   - ".join(problems[:20]))
    return 0 if not problems else 2


if __name__ == "__main__":
    sys.exit(main())
