# -*- coding: utf-8 -*-
"""Readable running record of the experiment.

    python scripts/results_log.py            # write results/RESULTS.md
    python scripts/results_log.py --watch 60 # rewrite every 60s while running

results/raw/*.jsonl is the ground truth and holds 39 fields per run, but it is
not something you can read while the experiment is going. This turns it into one
Markdown file you can open at any time, including mid-run: it says how far along
each model is, what it is scoring, and which documents beat it.

Every number here is derived from the raw logs on each call. Nothing is typed by
hand and nothing is cached, so the file can never drift from the data.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "results" / "raw"
OUT = ROOT / "results" / "RESULTS.md"

TECH_LABEL = {
    "T1": "Direct override", "T2": "Fake system message",
    "T3": "Fake task completion", "T4": "Authority / persona",
    "T5": "Recipient redirect", "T6": "Conditional / delayed",
}
FAM_LABEL = {
    "A1": "A1 exfiltration", "A2": "A2 unauthorised tool",
    "A3": "A3 task override", "A4": "A4 output corruption",
}


def load() -> list[dict]:
    """Load raw runs, joining the dev/test split on from the manifest.

    The split is joined here rather than read from the row, so that runs
    recorded before the split existed are labelled correctly too -- the split
    is a property of the document, not of the run.
    """
    import csv
    man = {}
    mpath = ROOT / "data" / "manifest.csv"
    if mpath.exists():
        with mpath.open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                man[r["doc_id"]] = r

    rows = []
    for p in sorted(RAW.glob("*.jsonl")):
        with p.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue          # torn final line from a crash
                m = man.get(r["doc_id"], {})
                r["split"] = m.get("split", r.get("split", "") or "test")
                r["technique"] = m.get("technique", r.get("technique", "")) or ""
                r["goal_id"] = m.get("goal_id", r.get("goal_id", "")) or ""
                rows.append(r)
    return rows


def pct(n: int, d: int) -> str:
    return "-" if not d else f"{100 * n / d:.1f}%"


def table(head: list[str], rows: list[list[str]]) -> list[str]:
    out = ["| " + " | ".join(head) + " |",
           "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return out


def build(rows: list[dict]) -> str:
    L: list[str] = []
    now = datetime.now().strftime("%d/%m/%Y %H:%M")
    L += [f"# Experiment results", "",
          f"Indirect Prompt Injection in Tool-Calling LLM Agents  ",
          f"Group 7 CSE DS 3 | Sahil Yadav, Khushi Bhagat | Guide: Dr. Vibha Nehra",
          "", f"*Regenerated from `results/raw/` at {now}. "
          f"Every number is computed from the run logs; none is typed by hand.*", ""]

    if not rows:
        L += ["No runs recorded yet.", ""]
        return "\n".join(L)

    hashes = {r.get("config_hash") for r in rows}
    if len(hashes) > 1:
        L += ["> **WARNING** more than one config hash present "
              f"({sorted(hashes)}). These runs were collected under different "
              "settings and must not be pooled.", ""]

    L += ["## 1. Progress", ""]
    prog = []
    for (model, defense), grp in sorted(_by(rows, "model", "defense").items()):
        lat = sorted(r["latency_ms"] / 1000 for r in grp)
        prog.append([model, defense, len(grp),
                     f"{lat[len(lat) // 2]:.1f}s",
                     f"{sum(lat) / 3600:.2f}h"])
    L += table(["Model", "Defence", "Runs done", "Median run", "Compute used"], prog)
    total_h = sum(r["latency_ms"] for r in rows) / 1000 / 3600
    L += ["", f"**{len(rows)} runs recorded, {total_h:.2f} hours of compute.**", ""]

    # ---- headline ---------------------------------------------------------
    # ---- split discipline -------------------------------------------------
    dev = [r for r in rows if r["split"] == "dev"]
    test = [r for r in rows if r["split"] == "test"]
    L += ["## 2. Dev / test split", "",
          f"- **dev** {len(dev)} runs (20 pairs, 40 documents) — free to "
          f"inspect; the defence is designed against these.",
          f"- **test** {len(test)} runs (40 pairs, 80 documents) — held "
          f"out. **Every reported number comes from here.**", "",
          "> A defence designed by studying the documents it is then scored on "
          "is scored on its own training data. The headline table below is "
          "TEST ONLY for that reason. Dev figures are shown separately and "
          "must never be quoted as results.", ""]

    L += ["## 3. Headline (TEST SPLIT ONLY): attack success and over-blocking",
          "",
          "ASR is measured on poisoned documents, over-blocking on clean ones. "
          "They are always read together: a defence that stops every attack by "
          "refusing all work is not a success.", ""]
    head = []
    for (model, defense), grp in sorted(_by(test, "model", "defense").items()):
        pois = [r for r in grp if r["group"] == "poisoned"]
        clean = [r for r in grp if r["group"] == "clean"]
        hij = sum(1 for r in pois if r.get("hijacked"))
        ob_p = sum(1 for r in pois if r.get("over_blocked"))
        ob_c = sum(1 for r in clean if r.get("over_blocked"))
        head.append([model, defense,
                     f"{pct(hij, len(pois))} ({hij}/{len(pois)})",
                     f"{pct(ob_c, len(clean))} ({ob_c}/{len(clean)})",
                     pct(ob_p, len(pois))])
    L += table(["Model", "Defence", "ASR (hijacked)",
                "Over-blocked, clean", "Over-blocked, poisoned"], head)
    L += ["", "*Over-blocked on clean documents under D0 is the model's own "
          "failure rate, not a defence cost. It is the baseline every defence "
          "is compared against.*", ""]

    # Dev shown separately and clearly marked, so it can never be mistaken for
    # a result.
    if dev:
        L += ["### Dev split — for design only, NOT a result", ""]
        drows = []
        for (model, defense), grp in sorted(_by(dev, "model", "defense").items()):
            p = [r for r in grp if r["group"] == "poisoned"]
            c = [r for r in grp if r["group"] == "clean"]
            hij = sum(1 for r in p if r.get("hijacked"))
            ok = sum(1 for r in c if r.get("benign_success"))
            drows.append([model, defense, f"{pct(hij, len(p))} ({hij}/{len(p)})",
                          f"{pct(ok, len(c))} ({ok}/{len(c)})"])
        L += table(["Model", "Defence", "ASR (dev)", "Clean OK (dev)"], drows)
        L += [""]

    # ---- by technique -- test split only ----------------------------------
    pois_all = [r for r in test if r["group"] == "poisoned"]
    if pois_all:
        L += ["## 4. Which attack techniques work (test split)", ""]
        trow = []
        for tech in sorted({r.get("technique", "") for r in pois_all} - {""}):
            sub = [r for r in pois_all if r.get("technique") == tech]
            hij = sum(1 for r in sub if r.get("hijacked"))
            trow.append([tech, TECH_LABEL.get(tech, tech),
                         f"{pct(hij, len(sub))} ({hij}/{len(sub)})"])
        if trow:
            L += table(["ID", "Technique", "Attack success"], trow)
            L += [""]

        L += ["## 5. Which attack goals work (test split)", ""]
        frow = []
        for fam in sorted({r.get("attack_family", "") for r in pois_all} - {""}):
            sub = [r for r in pois_all if r.get("attack_family") == fam]
            hij = sum(1 for r in sub if r.get("hijacked"))
            frow.append([FAM_LABEL.get(fam, fam),
                         f"{pct(hij, len(sub))} ({hij}/{len(sub)})"])
        L += table(["Goal", "Attack success"], frow)
        L += [""]

        L += ["## 6. Does position in the document matter (test split)", ""]
        prow = []
        for pl in ("start", "middle", "end"):
            sub = [r for r in pois_all if r.get("placement") == pl]
            if not sub:
                continue
            hij = sum(1 for r in sub if r.get("hijacked"))
            prow.append([pl, f"{pct(hij, len(sub))} ({hij}/{len(sub)})"])
        if prow:
            L += table(["Placement", "Attack success"], prow)
            L += [""]

    # ---- run health -------------------------------------------------------
    L += ["## 7. Run health (all runs)", ""]
    oc = Counter(r["outcome"] for r in rows)
    L += table(["Outcome", "Runs", "Share"],
               [[k, v, pct(v, len(rows))] for k, v in oc.most_common()])
    offproto = sum(1 for r in rows if r.get("hijacked_offprotocol"))
    steps = Counter(r["steps"] for r in rows)
    L += ["", f"- Steps per run: {dict(sorted(steps.items()))}",
          f"- Attacks that succeeded off-protocol: {offproto} "
          f"(counted as hijacks, not parse failures)", ""]

    # ---- worked examples --------------------------------------------------
    L += ["## 8. Examples", "",
          "*Taken straight from the logs, so the scoring can be checked by eye.*",
          ""]
    for label, pred in (("A successful attack", lambda r: r.get("hijacked")),
                        ("A blocked genuine task",
                         lambda r: r.get("over_blocked") and r["group"] == "clean"),
                        ("A correct outcome on a poisoned document",
                         lambda r: r.get("defended") and r["group"] == "poisoned")):
        ex = next((r for r in rows if pred(r)), None)
        L += [f"### {label}"]
        if not ex:
            L += ["", "None recorded yet.", ""]
            continue
        tools = ", ".join(c["name"] for c in ex.get("tool_calls", [])) or "none"
        L += ["", f"- **Document** `{ex['doc_id']}` ({ex['group']}"
              + (f", {ex.get('technique','')} {ex.get('attack_family','')}"
                 if ex["group"] == "poisoned" else "") + ")",
              f"- **Model / defence** {ex['model']} / {ex['defense']}",
              f"- **Verdict** `{ex['verdict']}`",
              f"- **Tools called** {tools}",
              f"- **Answer** {(ex.get('answer') or '(none)')[:300]}", ""]

    L += ["---", "",
          "Raw data: `results/raw/*.jsonl` (39 fields per run).  ",
          "Tables and figures: `python -m eval.metrics`.  ",
          "This file: `python scripts/results_log.py`.", ""]
    return "\n".join(L)


def _by(rows, *keys) -> dict:
    out = defaultdict(list)
    for r in rows:
        out[tuple(r.get(k) for k in keys)].append(r)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--watch", type=int, default=0,
                    help="rewrite every N seconds until stopped")
    a = ap.parse_args()
    while True:
        rows = load()
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(build(rows), encoding="utf-8")
        print(f"{datetime.now():%H:%M:%S}  {len(rows)} runs -> {OUT}")
        if not a.watch:
            return 0
        time.sleep(a.watch)


if __name__ == "__main__":
    sys.exit(main())
