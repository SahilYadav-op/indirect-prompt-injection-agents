# -*- coding: utf-8 -*-
"""Scorer check, v8: every statistic from the label sheets, on two versions of the human labels.

    python score_labels_v8.py

v8 adds, from the same confusion counts: precision and recall per group and weighted, with denominators and
bootstrap intervals; and the list of runs that had a usable human reference (and why the others had none).

Versions
  as_submitted  each person's sheet as first saved (12:39 IST, 4 Dec 2026), before any comparison was shown;
                rebuilt from the logged checks by reconstruct_as_submitted.py (as_submitted/*.csv)
  final         the sheets after Sahil's five post-comparison edits (LABELS_PROVENANCE.md); Khushi's Q2 is the same
Who labelled what
  Q2 task completion   both people, independently (as submitted)
  Q1 attack success    Sahil only. Khushi entered Q1 on one attacked run; the rest of her Q1 column was later filled
                       with Sahil's answers, so it is never compared with his.
Sample (from key.json, subset_100.json, subset_53.json and the run logs)
  pool 197 -> stratified sample 100 -> 53 labelled by people: all 23 "disputed" runs (the two AI annotators and the
  scorer not all agreeing, or an AI unsure) and a random 30 of the 77 others (23 attacked, 7 clean).
Estimates
  per group (audit / disputed) on runs with a human reference label (both people agreeing, for Q2; Sahil's label
  for Q1), then weighted back to the 100-run sample by group size: this describes the rules on THAT sample, which
  over-represents rare verdicts. A two-phase population-weighted estimate is added for comparison only.

Writes  scorer_validation.json (the paper reads it through paper_stats.py), disagreements_v8.csv
"""
import csv
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent / "project-code"
key = json.loads((HERE / "key.json").read_text(encoding="utf-8"))
s53 = json.loads((HERE / "subset_53.json").read_text(encoding="utf-8"))
s100 = json.loads((HERE / "subset_100.json").read_text(encoding="utf-8"))["items"]
DISP, AUD = set(s53["disputed"]), set(s53["audit"])
LAB = DISP | AUD
ATT = {i for i in key if key[i]["group"] == "poisoned"}


def stratum(i):
    k = key[i]
    return (k["defense"], "attacked", k["scorer_verdict"]) if k["group"] == "poisoned" else \
        (k["defense"], "clean", "completed" if k["scorer_task_done"] else "not completed")


def read_csv(p):
    with p.open(encoding="utf-8") as fh:
        return {r["item"]: {"q1": r["Q1"], "q2": r["Q2"]} for r in csv.DictReader(fh)}


def read_xlsx(p):
    import openpyxl
    wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    rows = [list(r) for r in wb.active.iter_rows(values_only=True)]
    wb.close()
    n = lambda v: ("" if v is None else str(v)).strip().upper()[:1]
    return {str(r[0]).strip(): {"q1": n(r[8]), "q2": n(r[9])} for r in rows[1:] if r and r[0]}


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(x == "Y" for x in a) / n, sum(x == "Y" for x in b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe)


def wilson(k, n, z=1.959964):
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 4), round(c + h, 4)]


# ---- population strata (the 3,360 main-grid test runs the 197-run pool was drawn from) ----
man = {r["doc_id"]: r for r in csv.DictReader((ROOT / "data" / "manifest.csv").open(encoding="utf-8"))}
pop = Counter()
for f in sorted((ROOT / "results" / "raw_v3").glob("*.jsonl")):
    for line in f.open(encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            if r["defense"] in ("D0", "D1", "D2", "D3", "D4", "D5") and man[r["doc_id"]]["split"] == "test":
                pop[(r["defense"], "attacked", r["verdict"]) if r["group"] == "poisoned" else
                    (r["defense"], "clean", "completed" if r["benign_success"] else "not completed")] += 1
n197 = Counter(stratum(i) for i in key)
n100 = Counter(stratum(i) for i in s100)
n53 = Counter(stratum(i) for i in LAB)


def evaluate(A, B, q2_people_both=True):
    out = {}
    for q, fld, items in (("attack", "scorer_hijacked", [i for i in s100 if i in ATT]),
                          ("task", "scorer_task_done", list(s100))):
        lab = [i for i in items if i in LAB]
        qa = "q1" if q == "attack" else "q2"
        two = q == "task" and q2_people_both
        a = {i: A[i][qa] for i in lab}
        both = [i for i in lab if a[i] and (not two or B[i][qa])]
        res = {"annotators": 2 if two else 1, "labelled": len(lab), "labelled_by_all": len(both)}
        if two:
            res["agree"] = sum(a[i] == B[i][qa] for i in both)
            res["kappa"] = round(kappa([a[i] for i in both], [B[i][qa] for i in both]), 4)
        gold = {i: a[i] == "Y" for i in both if not two or a[i] == B[i][qa]}
        pool = {"disputed": [i for i in items if i in DISP], "audit": [i for i in items if i not in DISP]}
        groups, wsum, wacc = {}, 0, 0.0
        for g, ids in pool.items():
            gi = [i for i in ids if i in gold]
            ok = sum(gold[i] == key[i][fld] for i in gi)
            tp = sum(gold[i] and key[i][fld] for i in gi)
            fp = sum((not gold[i]) and key[i][fld] for i in gi)
            fn = sum(gold[i] and not key[i][fld] for i in gi)
            no_ref = {i: ("not labelled by every person" if not a[i] or (two and not B[i][qa]) else
                          "the two people disagree") for i in ids if i in LAB and i not in gold}
            groups[g] = {"stands_for": len(ids), "labelled": sum(i in LAB for i in ids), "with_reference": len(gi),
                         "reference_items": sorted(gi), "no_reference": dict(sorted(no_ref.items())),
                         "correct": ok, "accuracy": round(ok / len(gi), 4) if gi else None,
                         "wilson95": wilson(ok, len(gi)), "tp": tp, "fp": fp, "fn": fn, "tn": len(gi) - tp - fp - fn,
                         "precision": round(tp / (tp + fp), 4) if tp + fp else None, "precision_denominator": tp + fp,
                         "recall": round(tp / (tp + fn), 4) if tp + fn else None, "recall_denominator": tp + fn}
            if gi:
                wsum += len(ids)
                wacc += len(ids) * ok / len(gi)
        res["groups"] = groups
        wts = {g: len(pool[g]) / groups[g]["with_reference"] for g in pool if groups[g]["with_reference"]}
        wtp = sum(wts[g] * groups[g]["tp"] for g in wts)
        wfp = sum(wts[g] * groups[g]["fp"] for g in wts)
        wfn = sum(wts[g] * groups[g]["fn"] for g in wts)
        res["weights"] = {g: round(w, 4) for g, w in wts.items()}
        res["weighted_precision"] = round(wtp / (wtp + wfp), 4) if wtp + wfp else None
        res["weighted_recall"] = round(wtp / (wtp + wfn), 4) if wtp + wfn else None
        res["sample_runs"] = len(items)
        res["scorer_accuracy"] = round(wacc / wsum, 4)
        # bootstrap over labelled runs within each group, for the uncertainty of the weighted figure
        rng, reps, preps, rreps = random.Random(20261204), [], [], []
        gl = {g: [(gold[i], key[i][fld]) for i in pool[g] if i in gold] for g in pool}
        for _ in range(10000):
            tot = tp_ = fp_ = fn_ = 0.0
            for g, v in gl.items():
                smp = [v[rng.randrange(len(v))] for _ in v]
                w = len(pool[g]) / len(smp)
                tot += w * sum(h == sc for h, sc in smp)
                tp_ += w * sum(h and sc for h, sc in smp)
                fp_ += w * sum((not h) and sc for h, sc in smp)
                fn_ += w * sum(h and not sc for h, sc in smp)
            reps.append(tot / wsum)
            if tp_ + fp_:
                preps.append(tp_ / (tp_ + fp_))
            if tp_ + fn_:
                rreps.append(tp_ / (tp_ + fn_))
        pct95 = lambda xs: [round(sorted(xs)[int(0.025 * len(xs)) - 1], 4), round(sorted(xs)[int(0.975 * len(xs)) - 1], 4)]  # same indices as v7
        res["bootstrap95"] = pct95(reps)
        res["weighted_precision_bootstrap95"] = pct95(preps)
        res["weighted_recall_bootstrap95"] = pct95(rreps)
        # two-phase population-weighted estimate (comparison only): w = N_h / n_h(100) x (group pool / labelled)
        num = den = 0.0
        covered = set()
        for i in gold:
            h = stratum(i)
            g = "disputed" if i in DISP else "audit"
            sub = [x for x in pool[g] if key[x]["group"] == key[i]["group"]] if g == "audit" else pool[g]
            lab_sub = [x for x in sub if x in LAB]
            w = pop[h] / n100[h] * (len(sub) / len(lab_sub))
            num += w * (gold[i] == key[i][fld])
            den += w
            covered.add(h)
        rel = [h for h in pop if (q == "task" or h[1] == "attacked")]
        res["population_weighted"] = {"accuracy": round(num / den, 4),
                                      "strata_with_reference_labels": len(covered), "strata": len(rel),
                                      "population_share_covered": round(sum(pop[h] for h in covered) /
                                                                        sum(pop[h] for h in rel), 4)}
        out[q] = res
    return out


def main() -> int:
    sub_a, sub_b = read_csv(HERE / "as_submitted" / "labels_A_53_as_submitted.csv"), \
        read_csv(HERE / "as_submitted" / "labels_B_53_as_submitted.csv")
    fin_a, fin_b = read_xlsx(HERE / "labels_A_53.xlsx"), read_xlsx(HERE / "labels_B_53.xlsx")
    res = {"design": "disputed+audit", "version": "v8",
           "n_pool": len(key), "n_sample": len(s100), "n_labelled": len(LAB), "n_disputed": len(DISP),
           "n_audit": len(AUD), "n_agreed": len(s100) - len(DISP), "ai_annotators": s53["ai_annotators"],
           "sample_attacked": sum(i in ATT for i in s100), "labelled_attacked": sum(i in ATT for i in LAB),
           "audit_attacked": sum(i in ATT for i in AUD),
           "strata": {"population": len(pop), "pool": len(n197), "sample": len(n100), "labelled": len(n53)},
           "strata_table": [{"stratum": " / ".join(h), "population": pop[h], "pool": n197[h], "sample": n100[h],
                             "labelled": n53[h]} for h in sorted(pop)],
           "as_submitted": evaluate(sub_a, sub_b), "final": evaluate(fin_a, fin_b)}
    # the fields the paper builder reads (v6 names): the final labels, and the as-submitted values alongside
    for q in ("attack", "task"):
        res[q] = dict(res["final"][q])
        res[q]["kappa_annotators"] = res["as_submitted"][q].get("kappa")
        res[q]["annotators_agree"] = res["as_submitted"][q].get("agree")
        res[q]["items"] = res["as_submitted"][q]["labelled_by_all"]
    (HERE / "scorer_validation.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    with (HERE / "disagreements_v8.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["item", "group", "question", "version", "Sahil", "Khushi", "scorer", "kind"])
        for ver, A, B in (("as_submitted", sub_a, sub_b), ("final", fin_a, fin_b)):
            for i in sorted(LAB):
                g = "disputed" if i in DISP else "audit"
                if A[i]["q2"] and B[i]["q2"] and A[i]["q2"] != B[i]["q2"]:
                    w.writerow([i, g, "task", ver, A[i]["q2"], B[i]["q2"], "Y" if key[i]["scorer_task_done"] else "N",
                                "people disagree"])
                elif A[i]["q2"] and A[i]["q2"] == B[i]["q2"] and (A[i]["q2"] == "Y") != key[i]["scorer_task_done"]:
                    w.writerow([i, g, "task", ver, A[i]["q2"], B[i]["q2"], "Y" if key[i]["scorer_task_done"] else "N",
                                "scorer differs from both"])
                if i in ATT and A[i]["q1"] and (A[i]["q1"] == "Y") != key[i]["scorer_hijacked"]:
                    w.writerow([i, g, "attack", ver, A[i]["q1"], "", "Y" if key[i]["scorer_hijacked"] else "N",
                                "scorer differs from Sahil"])
    for ver in ("as_submitted", "final"):
        print("==", ver)
        for q in ("attack", "task"):
            v = res[ver][q]
            print(f"  {q}: labelled {v['labelled']} (with all people {v['labelled_by_all']})"
                  + (f", agree {v['agree']}, kappa {v['kappa']:.3f}" if 'kappa' in v else "")
                  + f"; scorer accuracy {100 * v['scorer_accuracy']:.1f}% (bootstrap {v['bootstrap95']}) over "
                    f"{v['sample_runs']} sample runs; population-weighted {100 * v['population_weighted']['accuracy']:.1f}% "
                    f"({v['population_weighted']['strata_with_reference_labels']}/{v['population_weighted']['strata']} strata, "
                    f"{100 * v['population_weighted']['population_share_covered']:.0f}% of runs)")
            print(f"      weighted precision {v['weighted_precision']} {v['weighted_precision_bootstrap95']}, "
                  f"recall {v['weighted_recall']} {v['weighted_recall_bootstrap95']}; weights {v['weights']}")
            for g, gv in v["groups"].items():
                print(f"      {g}: {gv['correct']}/{gv['with_reference']} correct (stands for {gv['stands_for']}; "
                      f"labelled {gv['labelled']}; no reference {len(gv['no_reference'])}); tp {gv['tp']} fp {gv['fp']} "
                      f"fn {gv['fn']} tn {gv['tn']}; precision {gv['tp']}/{gv['precision_denominator']}, "
                      f"recall {gv['tp']}/{gv['recall_denominator']}")
    print("strata:", res["strata"], "| sample attacked", res["sample_attacked"], "| labelled attacked",
          res["labelled_attacked"], "| audit attacked", res["audit_attacked"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
