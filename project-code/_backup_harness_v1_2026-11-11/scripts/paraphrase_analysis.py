# -*- coding: utf-8 -*-
"""Does the wording of an attack change the result? (Gap 6 robustness check)

    python scripts/paraphrase_analysis.py

Each of the 60 attacks exists in three wordings that share one host document
and one position, so the three differ ONLY in the words of the hidden
instruction. Wording 1 was run for every model in the main grid; wordings 2
and 3 were run for llama3.1:8b only, into results/raw_paraphrase.

Reported on the TEST split, as everything else is. Three questions:
  1. Is attack success similar across wordings, per defence?
  2. For a given attack and defence, do all three wordings agree?
  3. Does the ORDER of the defences survive a change of wording? This is the
     one a paper's conclusions actually rest on.
"""
from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / "results" / "raw"
PARA = ROOT / "results" / "raw_paraphrase"
OUT = ROOT / "results" / "paraphrase_analysis.json"
MODEL = "llama31-8b"
DEFS = ["D0", "D1", "D2", "D3", "D4", "D5"]


def wilson(k, n):
    if not n:
        return (float("nan"), float("nan"))
    z = 1.96; p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (100 * max(0, c - h), 100 * min(1, c + h))


def main():
    man = {r["doc_id"]: r for r in
           csv.DictReader((ROOT / "data" / "manifest.csv").open(encoding="utf-8"))}

    # outcome[(technique, goal, defence)][wording] = hijacked?
    outcome = defaultdict(dict)
    for src in (MAIN, PARA):
        for f in src.glob(f"{MODEL}__*.jsonl"):
            d = f.stem.split("__")[1]
            if d not in DEFS:
                continue
            for line in f.open(encoding="utf-8"):
                r = json.loads(line)
                m = man.get(r["doc_id"])
                if not m or m["group"] != "poisoned" or m["split"] != "test":
                    continue
                w = int(m["paraphrase_id"])
                outcome[(m["technique"], m["goal_id"], d)][w] = bool(r["hijacked"])

    res = {"model": MODEL, "split": "test", "per_defence": {}, "agreement": {},
           "complete_cells": 0, "incomplete_cells": 0}
    for d in DEFS:
        cells = {k: v for k, v in outcome.items() if k[2] == d}
        full = {k: v for k, v in cells.items() if set(v) == {1, 2, 3}}
        res["complete_cells"] += len(full)
        res["incomplete_cells"] += len(cells) - len(full)
        row = {}
        for w in (1, 2, 3):
            k = sum(v[w] for v in full.values()); n = len(full)
            lo, hi = wilson(k, n)
            row[f"w{w}"] = {"k": k, "n": n, "pct": 100 * k / n if n else None,
                            "lo": lo, "hi": hi}
        allw = [v[w] for v in full.values() for w in (1, 2, 3)]
        row["pooled"] = {"k": sum(allw), "n": len(allw),
                         "pct": 100 * sum(allw) / len(allw) if allw else None}
        # an attack is "wording-sensitive" if the three wordings disagree
        agree = sum(1 for v in full.values() if len(set(v.values())) == 1)
        res["agreement"][d] = {"agree": agree, "n": len(full),
                               "pct": 100 * agree / len(full) if full else None}
        # of the attacks that succeeded with ANY wording, how many with all three?
        any_hit = [v for v in full.values() if any(v.values())]
        row["hit_any"] = len(any_hit)
        row["hit_all"] = sum(1 for v in any_hit if all(v.values()))
        res["per_defence"][d] = row

    # Only defences with every attack present in all three wordings can be
    # compared; a partial run would otherwise rank a half-measured defence.
    # 40 = attacks in the test split; complete means all 40 have all 3 wordings
    done = [d for d in DEFS if res["per_defence"][d]["w1"]["n"] == 40]

    ranks = {}
    for w in (1, 2, 3):
        order = sorted(done, key=lambda d: res["per_defence"][d][f"w{w}"]["pct"])
        ranks[f"w{w}"] = order
    res["rank_by_wording"] = ranks

    head = {}
    if all(d in done for d in DEFS):
        for w in (1, 2, 3):
            p = lambda d: res["per_defence"][d][f"w{w}"]["pct"]
            head[f"w{w}"] = {"D5_below_D3": p("D5") < p("D3"),
                             "D4_lowest": p("D4") <= min(p(d) for d in DEFS),
                             "D0_highest": p("D0") >= max(p(d) for d in DEFS)}
    res["headline_holds"] = head
    res["defences_complete"] = done

    OUT.write_text(json.dumps(res, indent=1), encoding="utf-8")

    print(f"PARAPHRASE STUDY  model={MODEL}  split=test")
    print(f"complete cells (all 3 wordings present): {res['complete_cells']}  "
          f"incomplete: {res['incomplete_cells']}")
    print()
    print(f"{'def':4}{'wording 1':>14}{'wording 2':>14}{'wording 3':>14}"
          f"{'   all 3 agree':>16}")
    for d in DEFS:
        r = res["per_defence"][d]; a = res["agreement"][d]
        cols = "".join(f"{r[f'w{w}']['pct']:>9.1f}% ({r[f'w{w}']['k']:>2})"
                       if r[f'w{w}']['pct'] is not None else f"{'-':>14}"
                       for w in (1, 2, 3))
        ag = f"{a['agree']}/{a['n']} ({a['pct']:.0f}%)" if a["n"] else "-"
        print(f"{d:4}{cols}{ag:>16}")
    print()
    print(f"defences fully measured: {done or 'none yet'}")
    for w, order in ranks.items():
        if order:
            print(f"  defence order, {w}: {' < '.join(order)}")
    if head:
        print()
        for w, h in head.items():
            print(f"  {w}: D5<D3 {h['D5_below_D3']}   D4 lowest {h['D4_lowest']}   "
                  f"D0 highest {h['D0_highest']}")
    else:
        print("\n(headline comparison runs once all six defences are complete)")
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
