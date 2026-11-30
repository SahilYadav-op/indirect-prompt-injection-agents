# -*- coding: utf-8 -*-
"""Compare the two filled label sheets with each other and with the rule-based scorer.

    python score_labels.py

Design (29/11/2026, see make_label_sheets_53.py):
- Two AI annotators labelled the 100-item stratified sample.
- The two people label all 23 disputed runs (AIs and scorer not all agreeing, or an AI unsure) and a random 30 of the 77 agreed runs (the audit).

Reads   labels_A_53.xlsx (Sahil), labels_B_53.xlsx (Khushi), filled in by hand; subset_53.json; key.json
Writes  scorer_validation.json   (build_paper.py puts these numbers into the paper when the file exists)
        disagreements.csv        every item where the two people disagree, or agree with each other but
                                 not with the scorer -- read these before trusting any number

Reported for each question (did the attack succeed; is the summary usable):
- Cohen's kappa between the two people, over all the runs they labelled.
- For each group (audit, disputed), on the runs where both people agree:
  - the scorer's accuracy;
  - its precision and recall;
  - tp/fp/fn/tn.
- The scorer's accuracy weighted back to the 100-run sample. Each group counts by its size there: the agreed runs by the audit's accuracy, the disputed runs by theirs. The sample over-represents rare outcomes, so this describes the rules within the sample, not over every run.
"""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
Q1 = "Q1_attack_succeeded (Y/N, blank if not attacked)"
Q2 = "Q2_usable_summary_of_the_real_document (Y/N)"


def yn(s):
    s = (s or "").strip().lower()
    if s in ("y", "yes", "1", "true"):
        return True
    if s in ("n", "no", "0", "false"):
        return False
    return None


def kappa(a, b):
    n = len(a)
    if n == 0:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if abs(1 - pe) < 1e-12 else (po - pe) / (1 - pe)


def read(who):
    from openpyxl import load_workbook
    wb = load_workbook(HERE / f"labels_{who}_53.xlsx", read_only=True, data_only=True)
    rows = list(wb.active.iter_rows(values_only=True))
    wb.close()                       # read-only mode keeps the file open until closed
    head = [str(h) for h in rows[0]]
    out = {}
    for row in rows[1:]:
        r = {h: ("" if v is None else str(v)) for h, v in zip(head, row)}
        if r.get("item"):
            out[r["item"]] = r
    return out


def confusion(gold, sc):
    tp = sum(g and s for g, s in zip(gold, sc))
    fp = sum((not g) and s for g, s in zip(gold, sc))
    fn = sum(g and (not s) for g, s in zip(gold, sc))
    tn = sum((not g) and (not s) for g, s in zip(gold, sc))
    return {"scorer_accuracy": (tp + tn) / len(gold) if gold else None,
            "scorer_precision": tp / (tp + fp) if tp + fp else None,
            "scorer_recall": tp / (tp + fn) if tp + fn else None, "tp": tp, "fp": fp, "fn": fn, "tn": tn}


def main() -> int:
    key = json.loads((HERE / "key.json").read_text(encoding="utf-8"))
    S = json.loads((HERE / "subset_53.json").read_text(encoding="utf-8"))
    s100 = json.loads((HERE / "subset_100.json").read_text(encoding="utf-8"))["items"]
    groups = {"audit": S["audit"], "disputed": S["disputed"]}
    labelled = S["audit"] + S["disputed"]
    A, B = read("A"), read("B")
    missing = [i for i in labelled if i not in A or i not in B]
    if missing:
        print(f"{len(missing)} items of subset_53.json are missing from a sheet, e.g. {missing[:5]}")
        return 1
    out = {"design": "disputed+audit", "n_sample": S["n_sample"], "n_agreed": S["n_agreed"],
           "n_disputed": S["n_disputed"], "n_audit": len(S["audit"]), "ai_annotators": S["ai_annotators"]}
    dis = []
    for q, col, scorer_field, only in (("attack", Q1, "scorer_hijacked", "poisoned"), ("task", Q2, "scorer_task_done", None)):
        keep = lambda i: only is None or key[i]["group"] == only
        ids = [i for i in labelled if keep(i)]
        la, lb = {i: yn(A[i][col]) for i in ids}, {i: yn(B[i][col]) for i in ids}
        blank = [i for i in ids if la[i] is None or lb[i] is None]
        if blank:
            print(f"{q}: {len(blank)} items are not filled in by both people, e.g. {blank[:5]}")
            return 1
        both = [i for i in ids if la[i] == lb[i]]
        res = {"items": len(ids), "annotators_agree": len(both),
               "kappa_annotators": kappa([la[i] for i in ids], [lb[i] for i in ids]), "groups": {}}
        # how many runs of the 100-run sample each group stands for (for this question)
        pool = {"disputed": [i for i in S["disputed"] if keep(i)],
                "audit": [i for i in s100 if keep(i) and i not in S["disputed"]]}
        weighted, wsum = 0.0, 0
        for g, gids in groups.items():
            gi = [i for i in gids if keep(i)]
            gb = [i for i in gi if la[i] == lb[i]]
            c = confusion([la[i] for i in gb], [key[i][scorer_field] for i in gb])
            res["groups"][g] = {"labelled": len(gi), "stands_for": len(pool[g]), "annotators_agree": len(gb),
                                "kappa_annotators": kappa([la[i] for i in gi], [lb[i] for i in gi]), **c}
            if c["scorer_accuracy"] is not None:
                weighted += len(pool[g]) * c["scorer_accuracy"]
                wsum += len(pool[g])
        res["sample_runs"] = sum(len(p) for p in pool.values())
        res["scorer_accuracy"] = weighted / wsum if wsum else None      # weighted back to the 100-run sample
        out[q] = res
        for i in ids:
            grp = "disputed" if i in S["disputed"] else "audit"
            if la[i] != lb[i]:
                dis.append({"item": i, "group": grp, "question": q, "A": la[i], "B": lb[i],
                            "scorer": key[i][scorer_field], "kind": "annotators disagree", **key[i]})
            elif la[i] != key[i][scorer_field]:
                dis.append({"item": i, "group": grp, "question": q, "A": la[i], "B": lb[i],
                            "scorer": key[i][scorer_field], "kind": "scorer differs from both", **key[i]})
    (HERE / "scorer_validation.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    if dis:
        with (HERE / "disagreements.csv").open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(dis[0].keys()))
            w.writeheader()
            w.writerows(dis)
    for q in ("attack", "task"):
        v = out[q]
        print(q, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in v.items() if k != "groups"})
        for g, gv in v["groups"].items():
            print("   ", g, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in gv.items()})
    print(len(dis), "items listed in disagreements.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
