# -*- coding: utf-8 -*-
"""File the sheet on which Sahil and Khushi decided the 11 disputed runs together, exactly as received, and check it.

    python intake_together.py ["<path>"]    (default: together/Decide 11 runs - Sahil and Khushi together.xlsx)

What it does, in this order (as intake_relabel.py does for the relabel sheets):
  1. hashes the file's bytes (SHA-256) before anything else touches it;
  2. copies it, byte for byte, to received/together__received_<time>.xlsx and makes the copy read-only (an earlier
     copy is never overwritten);
  3. checks the copy: the 'decide' tab has the columns as given, the IDs A01 to A11 in order, the item text of every
     run unchanged (against the blank relabel sheet as sent, through adjudication_key.json), and Y or N on every row;
  4. appends a receipt (file name, hash, times, check result, the 11 answers) to received/receipts.json.
It never edits the returned file.
"""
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
sys.path.insert(0, str(HERE))
from make_together_sheet import BLANK, COLS, RV, sha256  # noqa: E402  (the sheet as it was given)

RECV = HERE / "received"
DEFAULT = HERE / "together" / "Decide 11 runs - Sahil and Khushi together.xlsx"


def norm(v):
    return "" if v is None else str(v).replace("\r\n", "\n").strip()


def check(copy: Path):
    """(problems, {A-ID: {"Q2": "Y"/"N", "notes": str}}) for a filled sheet."""
    sent = dict(reversed(line.split(None, 1)) for line in (RV / "SHA256SUMS_sent.txt").read_text().splitlines())
    sent = {Path(k.strip().lstrip("*")).name: v for k, v in sent.items()}
    assert sha256(BLANK) == sent[BLANK.name], "the blank relabel sheet no longer matches its hash as sent"
    wb = load_workbook(BLANK, read_only=True)
    rows = list(wb.active.iter_rows(values_only=True))
    wb.close()
    head = [str(c) for c in rows[0]]
    item = {r[0]: {h: norm(v) for h, v in zip(head, r)} for r in rows[1:] if r and r[0]}
    key = json.loads((HERE / "adjudication_key.json").read_text(encoding="utf-8"))["new_id_to_relabel_id"]

    wb = load_workbook(copy, read_only=True, data_only=True)
    if "decide" not in wb.sheetnames:
        return ["no 'decide' tab"], {}
    got = [list(r) for r in wb["decide"].iter_rows(values_only=True)]
    wb.close()
    while got and all(v in (None, "") for v in got[-1]):
        got.pop()
    problems = []
    if [norm(c) for c in got[0][:len(COLS)]] != COLS or any(norm(v) for r in got for v in r[len(COLS):]):
        problems.append("the columns differ from the sheet as given")
    ids = [norm(r[0]) for r in got[1:]]
    if ids != sorted(key):
        problems.append(f"expected the IDs A01 to A11 in order; got {ids}")
    answers = {}
    for r in got[1:]:
        a = norm(r[0])
        if a not in key:
            continue
        src = item[key[a]]
        changed = [c for j, c in enumerate(COLS[1:7], start=1) if norm(r[j]) != src[c]]
        if changed:
            problems.append(f"{a}: changed {changed}")
        v = norm(r[7]).upper()
        if v not in ("Y", "N"):
            problems.append(f"{a}: the decision is {v!r}, not Y or N")
        answers[a] = {"Q2": v or None, "notes": norm(r[8]) or None}
    return problems, answers


def main() -> int:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    data = src.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    RECV.mkdir(exist_ok=True)
    now = datetime.now()
    copy = RECV / f"together__received_{now:%Y%m%d-%H%M%S}.xlsx"
    if copy.exists():
        print("a copy with this time stamp exists; run again in a second")
        return 1
    shutil.copyfile(src, copy)
    assert hashlib.sha256(copy.read_bytes()).hexdigest() == digest
    os.chmod(copy, stat.S_IREAD)
    problems, answers = check(copy)
    receipt = {"who": "Sahil and Khushi, together", "received": now.isoformat(timespec="seconds"),
               "original_name": src.name,
               "original_modified": datetime.fromtimestamp(src.stat().st_mtime).isoformat(timespec="seconds"),
               "stored_as": copy.name, "sha256": digest, "ok": not problems, "problems": problems[:50],
               "answers": {a: v["Q2"] for a, v in sorted(answers.items())}}
    log = RECV / "receipts.json"
    old = json.loads(log.read_text(encoding="utf-8")) if log.exists() else []
    log.write_text(json.dumps(old + [receipt], indent=1), encoding="utf-8")
    print(f"filed as {copy.name}\n  SHA-256 {digest}\n  answers {receipt['answers']}")
    print("  check: OK" if not problems else "  check: PROBLEMS\n   - " + "\n   - ".join(problems[:20]))
    return 0 if not problems else 2


if __name__ == "__main__":
    sys.exit(main())
