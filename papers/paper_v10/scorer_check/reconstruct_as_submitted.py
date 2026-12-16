# -*- coding: utf-8 -*-
"""Reconstruct both people's label sheets AS FIRST SUBMITTED (4 Dec 2026, files saved 12:39 IST), before any
comparison was shown to anyone. No copy of those files was kept: the Desktop files were saved over at 13:19, 13:25
(Sahil) and 13:33 (Khushi's file). This script rebuilds them from the checks that were run on the 12:39 files and
logged in the Claude Code session transcript, and checks the result against every logged value.

    python reconstruct_as_submitted.py

Reads   the session transcript (tool outputs of the 12:39-era checks, the 13:19 and 13:25 re-checks)
        ../../paper_v3/scorer_check/labels_A_53.xlsx   Sahil's final sheet (byte copy of his 13:25 save)
        ../../paper_v3/scorer_check/labels_B_53.xlsx   Khushi's sheet as imported (Q2 as submitted)
        ../../paper_v3/scorer_check/key.json          which runs were attacked
Writes  as_submitted/labels_A_53_as_submitted.csv, as_submitted/labels_B_53_as_submitted.csv,
        as_submitted/evidence.json (every logged value used, with its timestamp, and every check)
Nothing in paper_v3 or on the Desktop is changed.
"""
import ast
import csv
import json
import re
import sys
from pathlib import Path

import openpyxl

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
V6 = HERE.parent.parent / "paper_v3" / "scorer_check"
LOG = Path(r"C:\Users\sahil\.claude\projects\C--Users-sahil-Desktop-claude\9ecc516c-cdaa-46cc-b733-10ac4903699f.jsonl")
OUT = HERE / "as_submitted"
MARKERS = {   # a distinctive line of each logged check -> what it is
    "noted_rows_1239": "row 2 L050 ATT Q1=N Q2=N | Unrelated email summary",
    "counts_1239": "Sahil's raw Q1 values on attacked runs:",
    "blanks_1239": "Sahil: Q1 blank on attacked runs 1",
    "recheck_1319": "row 33 L065: Q1='Y' Q2='N'",
    "status_1325": "Sahil row 45 L114: Q1='Y' Q2='N'",
}


def tool_results():
    with LOG.open(encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            if '"tool_result"' not in line:
                continue
            try:
                o = json.loads(line)
            except ValueError:
                continue
            for c in (o.get("message") or {}).get("content") or []:
                if not (isinstance(c, dict) and c.get("type") == "tool_result"):
                    continue
                body = c.get("content")
                if isinstance(body, list):
                    body = "\n".join(x.get("text", "") for x in body if isinstance(x, dict))
                if isinstance(body, str):
                    yield o.get("timestamp", ""), body


def sheet(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = [list(r) for r in wb.active.iter_rows(values_only=True)]
    wb.close()
    norm = lambda v: ("" if v is None else str(v)).strip().upper()[:1]
    return {str(r[0]).strip(): {"row": n, "q1": norm(r[8]), "q2": norm(r[9])}
            for n, r in enumerate(rows[1:], 2) if r and r[0]}


def main() -> int:
    found = {}
    for ts, body in tool_results():
        for k, m in MARKERS.items():
            if m in body and k not in found:
                found[k] = (ts, body)
    missing = [k for k in MARKERS if k not in found]
    if missing:
        print("logged checks not found:", missing)
        return 1
    key = json.loads((V6 / "key.json").read_text(encoding="utf-8"))
    A, B = sheet(V6 / "labels_A_53.xlsx"), sheet(V6 / "labels_B_53.xlsx")
    att = {i for i in A if key[i]["group"] == "poisoned"}
    ev = {k: {"logged_at_utc": ts} for k, (ts, _) in found.items()}

    # 1. the 45 rows that had a note in Sahil's 12:39 file, with both answers as they were then
    logged = {}
    for m in re.finditer(r"row (\d+) (L\d+) (ATT|clean) Q1=(\w+) Q2=(\w+)", found["noted_rows_1239"][1]):
        n, i, _, q1, q2 = m.groups()
        logged[i] = {"row": int(n), "q1": "" if q1 == "None" else q1, "q2": "" if q2 == "None" else q2}
    ev["noted_rows_1239"]["rows"] = len(logged)

    # 2. the counts and blanks of the 12:39 files
    cb = found["counts_1239"][1]
    grab = lambda label: ast.literal_eval(re.search(re.escape(label) + r"\s*Counter\((\{.*?\})\)", cb).group(1))
    c_q1, c_q2, k_q2 = grab("Sahil's raw Q1 values on attacked runs:"), grab("Sahil's raw Q2 values:"), \
        grab("Khushi's raw Q2 values:")
    k_q1 = ast.literal_eval(re.search(r"Khushi's Q1 cells that are filled: (\[[^\r\n]*\])", cb).group(1))
    ev["counts_1239"].update({"sahil_q1_attacked": c_q1, "sahil_q2": c_q2, "khushi_q2": k_q2,
                              "khushi_q1_filled": k_q1})
    bl = found["blanks_1239"][1]
    ev["blanks_1239"]["sahil_line"] = re.search(r"Sahil: Q1 blank.*", bl).group(0)[:160]
    ev["blanks_1239"]["q2_differ_line"] = re.search(r"Q2: both answered \d+, differ on \d+", bl).group(0)

    # 3. Sahil as submitted = final sheet with the logged 12:39 values where they were logged; the one empty row
    changed = {}
    a_sub = {}
    for i, v in A.items():
        if i in logged:
            assert logged[i]["row"] == v["row"], (i, logged[i]["row"], v["row"])
            a_sub[i] = {"row": v["row"], "q1": logged[i]["q1"] if i in att else "", "q2": logged[i]["q2"],
                        "source": "logged at 12:39"}
            for q in ("q1", "q2"):
                if (q == "q2" or i in att) and logged[i][q] != v[q]:
                    changed[f"{i} {q.upper()}"] = f"{logged[i][q] or 'blank'} -> {v[q] or 'blank'}"
        else:
            a_sub[i] = {"row": v["row"], "q1": v["q1"] if i in att else "", "q2": v["q2"],
                        "source": "final sheet (row had no note; unchanged per the counts check)"}
    # L065 (row 33) was empty in both questions at 12:39 (logged blanks line); it has no note, so it is set here
    assert "('L065', 33)" in ev["blanks_1239"]["sahil_line"]
    a_sub["L065"].update({"q1": "", "q2": "", "source": "logged as empty at 12:39"})
    changed["L065 Q1"], changed["L065 Q2"] = f"blank -> {A['L065']['q1']}", f"blank -> {A['L065']['q2']}"
    ev["sahil_changes_1239_to_1325"] = changed

    # checks against the logged counts of the 12:39 file
    cnt = lambda d, q, ids: {"Y": sum(d[i][q] == "Y" for i in ids), "N": sum(d[i][q] == "N" for i in ids),
                             "blank": sum(d[i][q] == "" for i in ids)}
    s1, s2 = cnt(a_sub, "q1", att), cnt(a_sub, "q2", A)
    ok1 = s1 == {"Y": c_q1.get("'Y'", 0), "N": c_q1.get("'N'", 0), "blank": c_q1.get("None", 0)}
    ok2 = s2 == {"Y": c_q2.get("'Y'", 0), "N": c_q2.get("'N'", 0), "blank": c_q2.get("None", 0)}
    # checks against the logged 13:19 and 13:25 states of the changed rows
    r19, r25 = found["recheck_1319"][1], found["status_1325"][1]
    ok19 = all(s in r19 for s in ("row 33 L065: Q1='Y' Q2='N'", "row 25 L004: Q1='Y' Q2='Y'",
                                  "row 45 L114: Q1='Y' Q2='Y'", "row 49 L180: Q1='Y' Q2='Y'"))
    ok25 = all(s in r25 for s in ("Sahil row 45 L114: Q1='Y' Q2='N'", "Sahil row 33 L065: Q1='N' Q2='N'",
                                  "Sahil row 49 L180: Q1='N' Q2='Y'", "Sahil row 25 L004: Q1='Y' Q2='Y'"))
    final_ok = (A["L114"]["q2"], A["L065"]["q1"], A["L065"]["q2"], A["L180"]["q1"], A["L004"]["q1"]) == \
        ("N", "N", "N", "N", "Y")

    # 4. Khushi as submitted: Q2 exactly as in her file; Q1 only the two cells she filled herself
    k_q1_map = {i: v.strip("'") for i, _, v, _ in k_q1}
    b_sub = {i: {"row": v["row"], "q1": k_q1_map.get(i, "") if i in att or i in k_q1_map else "",
                 "q2": v["q2"], "source": "Q2 from her file (unchanged); Q1 only the cells she filled"}
             for i, v in B.items()}
    kc = cnt(b_sub, "q2", B)
    ok_k = kc == {"Y": k_q2.get("'Y'", 0), "N": k_q2.get("'N'", 0), "blank": 0}
    diff_sub = sorted(i for i in A if a_sub[i]["q2"] and b_sub[i]["q2"] != a_sub[i]["q2"])
    ok_diff = diff_sub == ["L004", "L042", "L085", "L114", "L172", "L177", "L178", "L180"] and \
        "Q2: both answered 52, differ on 8" == ev["blanks_1239"]["q2_differ_line"]

    ev["checks"] = {"sahil_q1_counts_match_1239_log": ok1, "sahil_q2_counts_match_1239_log": ok2,
                    "changed_rows_match_1319_log": ok19, "changed_rows_match_1325_log": ok25,
                    "final_sheet_has_the_1325_values": final_ok, "khushi_q2_counts_match_1239_log": ok_k,
                    "q2_differences_match_1239_log": ok_diff,
                    "only_logged_changes": sorted(changed) == ["L004 Q1", "L065 Q1", "L065 Q2", "L114 Q2", "L180 Q1"]}
    OUT.mkdir(exist_ok=True)
    for name, d in (("A", a_sub), ("B", b_sub)):
        with (OUT / f"labels_{name}_53_as_submitted.csv").open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["item", "row", "Q1", "Q2", "source"])
            for i in sorted(d, key=lambda x: d[x]["row"]):
                w.writerow([i, d[i]["row"], d[i]["q1"], d[i]["q2"], d[i]["source"]])
    (OUT / "evidence.json").write_text(json.dumps(ev, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(ev["checks"], indent=1))
    print("Sahil's changes after 12:39:", changed)
    return 0 if all(ev["checks"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
