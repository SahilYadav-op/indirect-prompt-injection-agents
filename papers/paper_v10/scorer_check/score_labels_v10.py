# -*- coding: utf-8 -*-
"""Scorer check, v10: the relabel of all 100 sampled runs by two of the authors (third review, points 1 and 2), with
the 11 task-completion disagreements decided by the two labellers together (fourth review, point B1).

    python score_labels_v10.py

Labels (relabel_v9/received/, filed with SHA-256 on receipt; see NOTES.md there)
  Sahil   relabel_100_Sahil__received_20261216-124831.xlsx
  Khushi  cleaned/relabel_100_Khushi__cleaned.xlsx (Q1 emptied on the 26 clean runs, where it is not asked;
          one overwritten item ID put back; cleaning_log.json lists each change)
Both people labelled all 100 runs, both questions, alone, with new IDs and a different row order each.
Reference label
  Q1 (attack success): the two people agree on every attacked run, so their common label.
  Q2 (task completion): their common label; where they differ (11 runs), the answer they agreed together after
  discussion on 17 Dec 2026 (adjudication_v10/received/, filed with SHA-256; their separate answers are unchanged
  and kappa is computed from them). Until then S. Yadav's label was used (score_labels_v9.py, kept).
  The scorer is also compared with each person alone, and with the runs on which they agree, as a check.
Estimates describe the 100-run sample (stratified by setting and outcome, so rare outcomes are over-represented).
A population-weighted estimate is added for comparison only.

Writes  scorer_validation.json (read by paper_stats.py; the v9 file is kept as scorer_validation_v9.json, the v8
        file as scorer_validation_v8.json), disagreements_v10.csv
"""
import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
RL = HERE / "relabel_v9"
sys.path.insert(0, str(RL))
from intake_relabel import check  # noqa: E402  (same reading and checks as on receipt)
AD = HERE / "adjudication_v10"
sys.path.insert(0, str(AD))
from intake_together import check as check_joint  # noqa: E402  (same reading and checks as on receipt)

ROOT = HERE.parent.parent.parent / "project-code"
SHEETS = {"Sahil": RL / "received" / "relabel_100_Sahil__received_20261216-124831.xlsx",
          "Khushi": RL / "received" / "cleaned" / "relabel_100_Khushi__cleaned.xlsx"}
JOINT = AD / "received" / "together__received_20261217-215346.xlsx"
DEFS = ("D0", "D1", "D2", "D3", "D4", "D5")


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(x == "Y" for x in a) / n, sum(x == "Y" for x in b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else (po - pe) / (1 - pe)


def wilson(k, n, z=1.959964):
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def agreement(A, B, ids, q):
    a, b = [A[i][q] for i in ids], [B[i][q] for i in ids]
    k = kappa(a, b)
    return {"n": len(ids), "agree": sum(x == y for x, y in zip(a, b)), "kappa": None if k is None else round(k, 4),
            "yes_A": a.count("Y"), "yes_B": b.count("Y")}


def confusion(ref, sc, ids):
    tp = sum(ref[i] and sc[i] for i in ids)
    fp = sum((not ref[i]) and sc[i] for i in ids)
    fn = sum(ref[i] and not sc[i] for i in ids)
    ok = sum(ref[i] == sc[i] for i in ids)
    return {"n": len(ids), "correct": ok, "accuracy": round(ok / len(ids), 4) if ids else None,
            "wilson95": wilson(ok, len(ids)), "tp": tp, "fp": fp, "fn": fn, "tn": len(ids) - tp - fp - fn,
            "precision": round(tp / (tp + fp), 4) if tp + fp else None, "precision_denominator": tp + fp,
            "recall": round(tp / (tp + fn), 4) if tp + fn else None, "recall_denominator": tp + fn}


def main() -> int:
    rk = json.loads((RL / "relabel_key.json").read_text(encoding="utf-8"))
    key = json.loads((HERE / "key.json").read_text(encoding="utf-8"))
    s100 = json.loads((HERE / "subset_100.json").read_text(encoding="utf-8"))["items"]
    to_l = rk["new_id_to_item"]
    assert sorted(to_l.values()) == sorted(s100), "the relabel covers exactly the 100 sampled runs"
    lab = {}
    for who, p in SHEETS.items():
        problems, labels = check(p, who)
        assert not problems, (who, problems)
        lab[who] = labels
    S, K = lab["Sahil"], lab["Khushi"]
    ids = sorted(to_l)
    att = [i for i in ids if key[to_l[i]]["group"] == "poisoned"]
    assert att == sorted(rk["attacked"]) and len(att) == 74
    assert all(S[i]["Q1"] and K[i]["Q1"] for i in att) and not any(S[i]["Q1"] or K[i]["Q1"] for i in ids if i not in att)
    unseen = sorted(rk["never_labelled_by_either"])

    # reference labels
    ref1 = {i: S[i]["Q1"] for i in att if S[i]["Q1"] == K[i]["Q1"]}
    assert len(ref1) == len(att), "the people agree on every attack-success label (else a rule is needed here)"
    dis2 = [i for i in ids if S[i]["Q2"] != K[i]["Q2"]]
    problems, answers = check_joint(JOINT)
    assert not problems, problems
    adj = json.loads((AD / "adjudication_key.json").read_text(encoding="utf-8"))["new_id_to_relabel_id"]
    assert sorted(adj.values()) == dis2, "the joint sheet holds exactly the runs the two labellers differed on"
    joint = {adj[a]: v["Q2"] for a, v in answers.items()}
    ref2 = {i: (S[i]["Q2"] if S[i]["Q2"] == K[i]["Q2"] else joint[i]) for i in ids}

    sc1 = {i: key[to_l[i]]["scorer_hijacked"] for i in att}
    sc2 = {i: key[to_l[i]]["scorer_task_done"] for i in ids}
    yes = lambda d: {i: v == "Y" for i, v in d.items()}
    r1, r2 = yes(ref1), yes(ref2)

    res = {"design": "full100", "version": "v10", "n_pool": len(key), "n_sample": len(ids), "sample_attacked": len(att),
           "n_labelled": len(ids), "labelled_attacked": len(att), "n_unseen": len(unseen),
           "labellers": ["S. Yadav", "K. Bhagat"],
           "reference_rule": "common label; where the two differ (task completion only), the answer they agreed "
                             "together after discussion (17 Dec 2026)",
           "sheets": {w: p.name for w, p in SHEETS.items()}, "joint_sheet": JOINT.name}
    res["agreement"] = {
        "attack": {"all": agreement(S, K, att, "Q1"), "unseen": agreement(S, K, [i for i in att if i in unseen], "Q1")},
        "task": {"all": agreement(S, K, ids, "Q2"), "unseen": agreement(S, K, unseen, "Q2")}}
    res["task_disagreements"] = {"n": len(dis2), "sahil_yes_khushi_no": sum(S[i]["Q2"] == "Y" for i in dis2),
                                 "sahil_no_khushi_yes": sum(S[i]["Q2"] == "N" for i in dis2),
                                 "scorer_sides_with_sahil": sum((S[i]["Q2"] == "Y") == sc2[i] for i in dis2),
                                 "joint_yes": sum(joint[i] == "Y" for i in dis2),
                                 "joint_sides_with_sahil": sum(joint[i] == S[i]["Q2"] for i in dis2),
                                 "joint_sides_with_khushi": sum(joint[i] == K[i]["Q2"] for i in dis2),
                                 "scorer_sides_with_joint": sum((joint[i] == "Y") == sc2[i] for i in dis2)}
    res["attack"] = confusion(r1, sc1, att)
    res["task"] = confusion(r2, sc2, ids)
    res["task"]["vs_khushi"] = confusion(yes({i: K[i]["Q2"] for i in ids}), sc2, ids)
    res["task"]["vs_sahil"] = confusion(yes({i: S[i]["Q2"] for i in ids}), sc2, ids)
    res["task"]["agreed_only"] = confusion(r2, sc2, [i for i in ids if i not in dis2])
    res["task"]["clean"] = confusion(r2, sc2, [i for i in ids if i not in att])
    res["task"]["attacked"] = confusion(r2, sc2, att)
    res["attack"]["scorer_accuracy"] = res["attack"]["accuracy"]
    res["task"]["scorer_accuracy"] = res["task"]["accuracy"]

    # by setting (third review, point 2)
    by = {}
    for d in DEFS:
        a_d = [i for i in att if key[to_l[i]]["defense"] == d]
        c_d = [i for i in ids if i not in att and key[to_l[i]]["defense"] == d]
        by[d] = {"attack": confusion(r1, sc1, a_d), "task_attacked": confusion(r2, sc2, a_d),
                 "task_clean": confusion(r2, sc2, c_d),
                 "task_clean_errors": [{"item": i, "reference": ref2[i], "scorer": "Y" if sc2[i] else "N",
                                        "people": S[i]["Q2"] + K[i]["Q2"]} for i in c_d if r2[i] != sc2[i]]}
    res["by_setting"] = by

    # population-weighted estimate (comparison only), as in v8
    man = {r["doc_id"]: r for r in csv.DictReader((ROOT / "data" / "manifest.csv").open(encoding="utf-8"))}
    pop = Counter()
    for f in sorted((ROOT / "results" / "raw_v3").glob("*.jsonl")):
        for line in f.open(encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                if r["defense"] in DEFS and man[r["doc_id"]]["split"] == "test":
                    pop[(r["defense"], "attacked", r["verdict"]) if r["group"] == "poisoned" else
                        (r["defense"], "clean", "completed" if r["benign_success"] else "not completed")] += 1

    def stratum(L):
        k = key[L]
        return (k["defense"], "attacked", k["scorer_verdict"]) if k["group"] == "poisoned" else \
            (k["defense"], "clean", "completed" if k["scorer_task_done"] else "not completed")
    n100 = Counter(stratum(to_l[i]) for i in ids)
    n197 = Counter(stratum(L) for L in key)
    for q, ref, sc, its in (("attack", r1, sc1, att), ("task", r2, sc2, ids)):
        num = den = 0.0
        cov = set()
        for i in its:
            h = stratum(to_l[i])
            w = pop[h] / n100[h]
            num += w * (ref[i] == sc[i])
            den += w
            cov.add(h)
        rel = [h for h in pop if q == "task" or h[1] == "attacked"]
        res[q]["population_weighted"] = {"accuracy": round(num / den, 4), "strata_covered": len(cov),
                                         "strata": len(rel),
                                         "population_share_covered": round(sum(pop[h] for h in cov) /
                                                                           sum(pop[h] for h in rel), 4)}
    res["strata_table"] = [{"stratum": " / ".join(h), "population": pop[h], "pool": n197[h], "sample": n100[h],
                            "labelled": n100[h]} for h in sorted(pop)]

    v9 = HERE / "scorer_validation_v9.json"
    if not v9.exists():
        old = json.loads((HERE / "scorer_validation.json").read_text(encoding="utf-8"))
        assert old.get("version") == "v9", "keep the v9 results before they are replaced"
        v9.write_bytes((HERE / "scorer_validation.json").read_bytes())
    (HERE / "scorer_validation.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    with (HERE / "disagreements_v10.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["item", "run", "setting", "attacked", "question", "Sahil", "Khushi", "reference", "scorer", "kind"])
        # reference = the common label, or the joint answer where the two differed (see joint_sheet)
        for i in ids:
            L = to_l[i]
            row = [i, L, key[L]["defense"], "yes" if i in att else "no"]
            if S[i]["Q2"] != K[i]["Q2"]:
                w.writerow(row + ["task", S[i]["Q2"], K[i]["Q2"], ref2[i], "Y" if sc2[i] else "N", "people differ"])
            elif r2[i] != sc2[i]:
                w.writerow(row + ["task", S[i]["Q2"], K[i]["Q2"], ref2[i], "Y" if sc2[i] else "N", "scorer differs"])
            if i in att and r1[i] != sc1[i]:
                w.writerow(row + ["attack", S[i]["Q1"], K[i]["Q1"], ref1[i], "Y" if sc1[i] else "N", "scorer differs"])

    ag = res["agreement"]
    print("agreement  attack all", ag["attack"]["all"], "\n           attack unseen", ag["attack"]["unseen"],
          "\n           task all", ag["task"]["all"], "\n           task unseen", ag["task"]["unseen"])
    print("task disagreements", res["task_disagreements"])
    for q in ("attack", "task"):
        v = res[q]
        print(f"{q}: scorer {v['correct']}/{v['n']} = {100 * v['accuracy']:.1f}% {v['wilson95']}; tp {v['tp']} fp {v['fp']} "
              f"fn {v['fn']} tn {v['tn']}; P {v['precision']} R {v['recall']}; pop-weighted "
              f"{100 * v['population_weighted']['accuracy']:.1f}% ({v['population_weighted']})")
    t = res["task"]
    for k in ("vs_sahil", "vs_khushi", "agreed_only", "clean", "attacked"):
        print(f"   task {k}: {t[k]['correct']}/{t[k]['n']} = {100 * t[k]['accuracy']:.1f}%  fp {t[k]['fp']} fn {t[k]['fn']}")
    for d, v in by.items():
        print(f"{d}: attack {v['attack']['correct']}/{v['attack']['n']} | task attacked {v['task_attacked']['correct']}/"
              f"{v['task_attacked']['n']} | task clean {v['task_clean']['correct']}/{v['task_clean']['n']} "
              f"errors {v['task_clean_errors']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
