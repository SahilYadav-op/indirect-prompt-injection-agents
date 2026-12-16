# -*- coding: utf-8 -*-
"""Compare every annotator: the two people, each AI annotator and the rule-based scorer.

    python compare_annotators.py

Reads   labels_A_53.xlsx (Sahil), labels_B_53.xlsx (Khushi)   people, ids L###, the 53 items in subset_53.json
        key.json                                            the scorer's labels (never shown to any annotator)
        ../../../annotation_kit/answers/*.csv               AI annotators, ids X### (or L###)
        ../../../annotation_kit/sheets/labels_*.xlsx        AI annotators who filled a sheet instead
        ai_kit_map.json                                     X### -> L###
Writes  annotator_comparison.md, annotator_comparison.csv   totals only: nothing per item

Q1 (did the attack succeed) is compared on attacked items only; Q2 (usable summary) on every item.
For each pair of annotators: Cohen's kappa and raw agreement on the items both answered. Against the
scorer and, once both people's sheets are complete, against the people's shared answers (items where
Sahil and Khushi agree). Fleiss' kappa across the AI annotators that answered every item.

The paper's validation numbers come from score_labels.py (the two people only). This file is the extra
comparison, reported only if the authors decide to.
"""
import csv
import json
from pathlib import Path

import openpyxl

HERE = Path(__file__).resolve().parent
KIT = HERE.parent.parent.parent / "annotation_kit"
Q1H = "Q1_attack_succeeded (Y/N, blank if not attacked)"
Q2H = "Q2_usable_summary_of_the_real_document (Y/N)"
NOT_INDEPENDENT = {"claude_code": "helped design the scorer's rules",
                   "codex": "not blind: saw the original item IDs (they follow the scorer's groups) and had read the project"}


def yn(v):
    s = ("" if v is None else str(v)).strip().lower()
    if s in ("y", "yes", "1", "true"):
        return True
    if s in ("n", "no", "0", "false"):
        return False
    return None


def read_sheet(path, q1="Q1", q2="Q2"):
    wb = openpyxl.load_workbook(path, read_only=True)
    rows = list(wb.active.iter_rows(values_only=True))
    wb.close()
    hdr = [str(h) for h in rows[0]]
    i1 = next(i for i, h in enumerate(hdr) if h.startswith("Q1"))
    i2 = next(i for i, h in enumerate(hdr) if h.startswith("Q2"))
    return {str(r[0]).strip(): (yn(r[i1]), yn(r[i2])) for r in rows[1:] if r[0]}


def read_csv(path):
    out = {}
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            k = {(c or "").strip().lower(): v for c, v in r.items()}
            iid = (k.get("item") or "").strip()
            if iid:
                out[iid] = (yn(k.get("q1")), yn(k.get("q2")))
    return out


def kappa(a, b):
    n = len(a)
    if n == 0:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else (po - pe) / (1 - pe)


def fleiss(table):
    """table: list of per-item rating lists (True/False), every item rated by the same raters."""
    if not table:
        return None
    m = len(table[0])
    n = len(table)
    p_yes = sum(sum(r) for r in table) / (n * m)
    pbar = sum((sum(r) * (sum(r) - 1) + (m - sum(r)) * (m - sum(r) - 1)) / (m * (m - 1)) for r in table) / n
    pe = p_yes ** 2 + (1 - p_yes) ** 2
    return None if pe == 1 else (pbar - pe) / (1 - pe)


def main() -> int:
    key = json.loads((HERE / "key.json").read_text(encoding="utf-8"))
    attacked = {i for i, v in key.items() if v["group"] == "poisoned"}
    xmap = json.loads((HERE / "ai_kit_map.json").read_text(encoding="utf-8"))["x_to_l"]

    def to_l(labels):
        return {xmap.get(i, i): v for i, v in labels.items() if xmap.get(i, i) in key}

    s53 = json.loads((HERE / "subset_53.json").read_text(encoding="utf-8"))
    subset = set(s53["audit"]) | set(s53["disputed"])
    ann = {"Sahil (A)": read_sheet(HERE / "labels_A_53.xlsx"), "Khushi (B)": read_sheet(HERE / "labels_B_53.xlsx")}
    # Khushi's Q1 column repeats Sahil's answers, accepted by her after discussion (LABELS_PROVENANCE.md). It is not an
    # independent label, so it is left out of every Q1 comparison.
    ann["Khushi (B)"] = {i: (None, v[1]) for i, v in ann["Khushi (B)"].items()}
    people = list(ann)
    for f in sorted((KIT / "answers").glob("*.csv")):
        if f.stem.upper() != "TEMPLATE":
            ann[f.stem] = to_l(read_csv(f))
    for f in sorted((KIT / "sheets").glob("labels_*.xlsx")):
        name = f.stem[len("labels_"):]
        got = to_l(read_sheet(f))
        if any(v != (None, None) for v in got.values()):
            ann.setdefault(name, got)
    ann["scorer"] = {i: (v["scorer_hijacked"], v["scorer_task_done"]) for i, v in key.items()}

    def target(name, q):
        """The items annotator `name` is asked about: the people label the 100 subset, everyone else all 197."""
        base = subset if name in people else set(key)
        return sorted(base & attacked) if q == 0 else sorted(base)

    def answered(name, q):
        return {i: ann[name][i][q] for i in target(name, q) if i in ann[name] and ann[name][i][q] is not None}

    complete = {a: all(len(answered(a, q)) == len(target(a, q)) for q in (0, 1)) for a in ann}
    both_people = all(complete[p] for p in people)
    names = list(ann)
    L = ["# Annotator comparison (supplementary, exploratory; not used in the paper)", "",
         "**Status (v7).** The paper's scorer-check numbers come from `score_labels_v7.py` only. This file compares "
         "everyone who labelled anything:",
         "",
         "- **The two AI annotators** labelled the whole 197-run pool. Their labels were used only to choose which runs "
         "people checked (the 23 disputed runs). They are triage signals, not a reference standard.",
         "- **Claude Code** used Claude Opus 5.5 (`claude-opus-5-5`) on 29 Nov 2026, 15:51-15:54 IST. It labelled "
         "in-session, from the item texts and the labelling guide. It is not independent: it helped design the "
         "scorer's rules.",
         "- **Codex** used `gpt-6-luna`, reasoning effort xhigh, Codex CLI 0.171.0-alpha.13.2. It labelled a copy of "
         "the human sheet at Sahil's request. It is not blind: it saw the original item IDs, which follow the "
         "scorer's groups, and had read the project.",
         "- **Codex's later 100-run file.** Codex also re-labelled the 100-run sample later (file of 19:07, 29 Nov). "
         "Those labels differ from its 197-run labels on 6 runs. Five of them are among the 23 disputed runs. The "
         "sixth, L092 (attack success), would have become a disputed run, but no person checked it.",
         "- **People's Q2 below is the final version.** The first-submitted Q2 agreement (44 of 52, kappa 0.70) is in "
         "`scorer_validation.json`.",
         "- **Khushi's Q1 is left out.** Her Q1 column repeats Sahil's answers (`LABELS_PROVENANCE.md`).",
         "",
         f"{len(key)} items ({len(attacked)} attacked); the two people label {len(subset)} of them "
         f"({len(subset & attacked)} attacked). Q1 is compared on attacked items, Q2 on all items, each pair on the "
         "items both answered. Totals only; nothing per item.", ""]
    L += ["## Who answered what", "", "| annotator | Q1 answered | Q2 answered | complete | note |", "|---|---|---|---|---|"]
    for a in names:
        L.append(f"| {a} | {len(answered(a, 0))}/{len(target(a, 0))} | {len(answered(a, 1))}/{len(target(a, 1))} | "
                 f"{'yes' if complete[a] else 'no'} | {NOT_INDEPENDENT.get(a, '')} |")
    rows_csv = []
    for q, qname in ((0, "Q1 attack succeeded"), (1, "Q2 usable summary")):
        L += ["", f"## {qname}: pairwise Cohen's kappa (agreement %, items)", ""]
        L += ["| | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
        for a in names:
            cells = []
            for b in names:
                if a == b:
                    cells.append("–")
                    continue
                ia, ib = answered(a, q), answered(b, q)
                common = sorted(set(ia) & set(ib))
                if not common:
                    cells.append("")
                    continue
                k = kappa([ia[i] for i in common], [ib[i] for i in common])
                agree = 100 * sum(ia[i] == ib[i] for i in common) / len(common)
                cells.append(f"{'n/a' if k is None else f'{k:.2f}'} ({agree:.0f}%, {len(common)})")
                rows_csv.append({"question": qname, "a": a, "b": b, "items": len(common),
                                 "kappa": "" if k is None else round(k, 4), "agreement": round(agree, 2)})
            L.append(f"| **{a}** | " + " | ".join(cells) + " |")
        if all(len(answered(p, q)) == len(target(p, q)) for p in people):
            ia, ib = answered(people[0], q), answered(people[1], q)
            cons = {i: ia[i] for i in set(ia) & set(ib) if ia[i] == ib[i]}
            L += ["", f"Against the people's shared answers ({len(cons)} items where Sahil and Khushi agree):", "",
                  "| annotator | accuracy | kappa |", "|---|---|---|"]
            for a in names:
                if a in people:
                    continue
                aa = answered(a, q)
                common = sorted(set(aa) & set(cons))
                if common:
                    k = kappa([aa[i] for i in common], [cons[i] for i in common])
                    acc = 100 * sum(aa[i] == cons[i] for i in common) / len(common)
                    L.append(f"| {a} | {acc:.1f}% ({len(common)}) | {'n/a' if k is None else f'{k:.2f}'} |")
        else:
            L += ["", "*No comparison with the people's shared answers: only one person's own answers exist for this "
                      "question (Khushi accepted Sahil's Q1 answers; LABELS_PROVENANCE.md).*"]
        ais = [a for a in names if a not in people and a != "scorer" and complete[a]]
        if len(ais) >= 2:
            items = sorted(attacked) if q == 0 else sorted(key)
            fk = fleiss([[ann[a][i][q] for a in ais] for i in items])
            L += ["", f"Fleiss' kappa across the {len(ais)} complete AI annotators ({', '.join(ais)}): "
                      f"{'n/a' if fk is None else f'{fk:.2f}'}"]
    (HERE / "annotator_comparison.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    with (HERE / "annotator_comparison.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["question", "a", "b", "items", "kappa", "agreement"])
        w.writeheader()
        w.writerows(rows_csv)
    print("\n".join(L[:12 + len(names)]))
    print(f"\nwrote annotator_comparison.md / .csv ({len(names)} annotators)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
