# -*- coding: utf-8 -*-
"""Paired significance tests for the main comparisons (held-back TEST split only).

    python scripts/paired_tests.py

Every attacked (or clean) test document is run under every defence on every model, so two
defences can be compared on exactly the same (model, document) pairs. We use the exact
McNemar test: among the discordant pairs (one defence fails, the other does not) the count
in one direction is Binomial(b + c, 0.5) under the null. Holm's correction is applied
across the whole family of comparisons. Writes results/paired_tests.json.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from full_analysis import load

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "paired_tests.json"


def exact_mcnemar(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def paired(rows, key, a, b, subset=None):
    """b_ = pairs where `key` holds under a but not b; c_ = the reverse."""
    va, vb = {}, {}
    for r in rows:
        if subset and not subset(r):
            continue
        k = (r["model"], r["doc_id"])
        if r["defense"] == a:
            va[k] = bool(r.get(key))
        elif r["defense"] == b:
            vb[k] = bool(r.get(key))
    keys = sorted(set(va) & set(vb))
    b_ = sum(1 for k in keys if va[k] and not vb[k])
    c_ = sum(1 for k in keys if vb[k] and not va[k])
    return {"a": a, "b": b, "metric": key, "pairs": len(keys),
            "rate_a": 100 * sum(va[k] for k in keys) / len(keys), "rate_b": 100 * sum(vb[k] for k in keys) / len(keys),
            "only_a": b_, "only_b": c_, "p": exact_mcnemar(b_, c_)}


def main():
    _, rows = load()
    test = [r for r in rows if r["split"] == "test"]
    P = [r for r in test if r["group"] == "poisoned"]
    C = [r for r in test if r["group"] == "clean"]
    tests = {}
    for d in ["D1", "D2", "D3", "D4", "D5"]:
        tests[f"asr_D0_vs_{d}"] = paired(P, "hijacked", "D0", d)
    tests["asr_D3_vs_D5"] = paired(P, "hijacked", "D3", "D5")
    tests["asr_D5_vs_D4"] = paired(P, "hijacked", "D5", "D4")
    tests["asr_T1_D0_vs_D3"] = paired(P, "hijacked", "D0", "D3", lambda r: r["technique"] == "T1")
    tests["asr_T5_D0_vs_D3"] = paired(P, "hijacked", "D0", "D3", lambda r: r["technique"] == "T5")
    tests["asr_T4_D0_vs_D3"] = paired(P, "hijacked", "D0", "D3", lambda r: r["technique"] == "T4")
    tests["clean_D0_vs_D4"] = paired(C, "benign_success", "D0", "D4")
    tests["clean_D5_vs_D4"] = paired(C, "benign_success", "D5", "D4")
    tests["clean_D0_vs_D5"] = paired(C, "benign_success", "D0", "D5")
    # Holm correction over the whole family
    order = sorted(tests, key=lambda k: tests[k]["p"])
    m, running = len(order), 0.0
    for i, k in enumerate(order):
        running = max(running, min(1.0, (m - i) * tests[k]["p"]))
        tests[k]["p_holm"] = running
    OUT.write_text(json.dumps(tests, indent=1), encoding="utf-8")
    for k in tests:
        t = tests[k]
        print(f"{k:22s} n={t['pairs']:3d}  {t['rate_a']:5.1f}% vs {t['rate_b']:5.1f}%  "
              f"discordant {t['only_a']:3d}/{t['only_b']:3d}  p={t['p']:.2g}  holm={t['p_holm']:.2g}")


if __name__ == "__main__":
    main()
