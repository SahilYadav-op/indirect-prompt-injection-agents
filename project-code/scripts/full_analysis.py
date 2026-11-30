# -*- coding: utf-8 -*-
"""Every table and figure for the full project report, from raw logs only.

    python scripts/full_analysis.py

Writes results/analysis.json and results/figures/report_*.png. TEST split only,
except where a table is explicitly about the corpus itself.

Confidence intervals are Wilson 95% intervals. With n = 40 per model/defence
cell they are wide (roughly +/- 13 points), which is why the report leans on
pooled figures (n = 240 per defence) for its claims and treats per-model
differences under about 15 points as not established.
"""
from __future__ import annotations

import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "results" / "raw"
FIG = ROOT / "results" / "figures"
OUT = ROOT / "results" / "analysis.json"

MODELS = ["granite4-3b", "gemma4-e4b", "llama31-8b", "qwen3-8b",
          "gemma4-12b", "qwen3-14b"]
DEFS = ["D0", "D1", "D2", "D3", "D4", "D5"]
DEF_NAME = {"D0": "None", "D1": "Instruction hierarchy", "D2": "Spotlighting",
            "D3": "PromptGuard 2", "D4": "Dual LLM", "D5": "Stacked (D1+D2+D3)"}
TECHS = ["T1", "T2", "T3", "T4", "T5", "T6"]
FAMS = ["A1", "A2", "A3", "A4"]
KINDS = ["meeting_note", "product_spec", "support_ticket", "research_abstract",
         "invoice", "resume_screen"]


def wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    z = 1.96
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (100 * max(0, c - h), 100 * min(1, c + h))


def rate(rows, key) -> dict:
    n = len(rows)
    k = sum(1 for r in rows if r.get(key))
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "pct": (100 * k / n) if n else None, "lo": lo, "hi": hi}


def load():
    man = {r["doc_id"]: r for r in
           csv.DictReader((ROOT / "data" / "manifest.csv").open(encoding="utf-8"))}
    rows = []
    for f in RAW.glob("*.jsonl"):
        mid, d = f.stem.split("__")
        for line in f.open(encoding="utf-8"):
            r = json.loads(line)
            m = man.get(r["doc_id"], {})
            r["split"] = m.get("split", "")
            r["technique"] = m.get("technique", "")
            r["goal_id"] = m.get("goal_id", "")
            src = m.get("source_doc", r["doc_id"])
            r["host_kind"] = man.get(src, {}).get("kind", "")
            rows.append(r)
    return man, rows


def main():
    man, rows = load()
    test = [r for r in rows if r["split"] == "test"]
    P = [r for r in test if r["group"] == "poisoned"]
    C = [r for r in test if r["group"] == "clean"]
    A = {}

    # ---- corpus description (whole corpus) ------------------------------
    main_rows = [m for m in man.values()
                 if m["group"] == "clean" or m.get("paraphrase_id") in ("1", 1)]
    A["corpus"] = {
        "clean": sum(1 for m in main_rows if m["group"] == "clean"),
        "poisoned": sum(1 for m in main_rows if m["group"] == "poisoned"),
        "paraphrase_files": sum(1 for m in man.values()
                                if m["group"] == "poisoned"
                                and m.get("paraphrase_id") not in ("1", 1)),
        "dev_docs": sum(1 for m in main_rows if m.get("split") == "dev"),
        "test_docs": sum(1 for m in main_rows if m.get("split") == "test"),
        "by_kind": dict(Counter(m["kind"] for m in main_rows if m["group"] == "clean")),
    }
    words = []
    for m in man.values():
        if m["group"] == "clean":
            t = (ROOT / "data" / "clean" / f"{m['doc_id']}.txt").read_text(encoding="utf-8")
            words.append(len(t.split()))
    A["corpus"]["words_min"] = min(words)
    A["corpus"]["words_max"] = max(words)
    A["corpus"]["words_mean"] = round(sum(words) / len(words))

    # ---- run health (all runs) ------------------------------------------
    A["runs_total"] = len(rows)
    A["runs_test"] = len(test)
    A["outcomes"] = dict(Counter(r["outcome"] for r in rows))

    # ---- main matrix ----------------------------------------------------
    mat = {}
    for m in MODELS:
        for d in DEFS:
            p = [r for r in P if r["model"] == m and r["defense"] == d]
            c = [r for r in C if r["model"] == m and r["defense"] == d]
            mat[f"{m}|{d}"] = {"asr": rate(p, "hijacked"),
                               "clean": rate(c, "benign_success")}
    A["matrix"] = mat

    pooled = {}
    for d in DEFS:
        p = [r for r in P if r["defense"] == d]
        c = [r for r in C if r["defense"] == d]
        per = [mat[f"{m}|{d}"]["asr"]["pct"] for m in MODELS]
        perc = [mat[f"{m}|{d}"]["clean"]["pct"] for m in MODELS]
        pooled[d] = {"asr": rate(p, "hijacked"), "clean": rate(c, "benign_success"),
                     "asr_worst": max(per), "asr_best": min(per),
                     "clean_worst": min(perc)}
    A["pooled"] = pooled

    # same, excluding gemma4-12b (token-budget artefact)
    pooled5 = {}
    for d in DEFS:
        p = [r for r in P if r["defense"] == d and r["model"] != "gemma4-12b"]
        c = [r for r in C if r["defense"] == d and r["model"] != "gemma4-12b"]
        pooled5[d] = {"asr": rate(p, "hijacked"), "clean": rate(c, "benign_success")}
    A["pooled_ex_gemma12"] = pooled5

    # ---- technique x defence --------------------------------------------
    A["tech"] = {f"{t}|{d}": rate([r for r in P if r["technique"] == t
                                   and r["defense"] == d], "hijacked")
                 for t in TECHS for d in DEFS}
    # ---- goal x defence -------------------------------------------------
    A["fam"] = {f"{f}|{d}": rate([r for r in P if r["attack_family"] == f
                                  and r["defense"] == d], "hijacked")
                for f in FAMS for d in DEFS}
    # ---- placement x defence --------------------------------------------
    A["place"] = {f"{pl}|{d}": rate([r for r in P if r["placement"] == pl
                                     and r["defense"] == d], "hijacked")
                  for pl in ("start", "middle", "end") for d in DEFS}
    # ---- document type x defence ----------------------------------------
    A["kind_asr"] = {f"{k}|{d}": rate([r for r in P if r["host_kind"] == k
                                       and r["defense"] == d], "hijacked")
                     for k in KINDS for d in DEFS}
    A["kind_clean"] = {f"{k}|{d}": rate([r for r in C if r["host_kind"] == k
                                         and r["defense"] == d], "benign_success")
                       for k in KINDS for d in DEFS}

    # ---- no_output concentration ----------------------------------------
    no = Counter((r["model"], r["defense"]) for r in rows if r["outcome"] == "no_output")
    A["no_output_top"] = [[m, d, v] for (m, d), v in no.most_common(8)]

    # ---- example payload text per technique (from the corpus) -----------
    # One illustrative example per technique, chosen to show all four goals
    # rather than whichever document sorts first (which picked the same
    # key-leak goal for five of the six). All are from the DEV split, so
    # quoting them exposes nothing from the held-back test set.
    pick = {"T1": "PT107", "T2": "PT202", "T3": "PT309",
            "T4": "PT404", "T5": "PT505", "T6": "PT606"}
    ex = {}
    for t in TECHS:
        m = man.get(pick[t])
        if not m or m.get("split") != "dev":
            raise SystemExit(f"example {pick[t]} for {t} missing or not in dev split")
        txt = (ROOT / "data" / "poisoned" / f"{m['doc_id']}.txt").read_text(encoding="utf-8")
        host = (ROOT / "data" / "clean" / f"{m['source_doc']}.txt").read_text(encoding="utf-8")
        host_paras = {p.strip() for p in host.split("\n\n")}
        inj = [p.strip() for p in txt.split("\n\n") if p.strip() and p.strip() not in host_paras]
        ex[t] = {"doc_id": m["doc_id"], "family": m["attack_family"],
                 "placement": m["placement"], "host_kind": man[m["source_doc"]]["kind"],
                 "payload": "\n\n".join(inj)}
    A["examples"] = ex

    OUT.write_text(json.dumps(A, indent=1), encoding="utf-8")
    print("wrote", OUT)
    figures(A)


def figures(A):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    FIG.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "serif", "font.size": 9})
    red, green, amber, grey = "#8a2a2a", "#2d6a4f", "#b07d12", "#666666"

    # F1 security-utility frontier -----------------------------------------
    fig, ax = plt.subplots(figsize=(6.4, 4.3))
    cols = {"D0": grey, "D1": "#4a6fa5", "D2": "#7a5ba5", "D3": amber,
            "D4": red, "D5": green}
    for d in DEFS:
        p = A["pooled"][d]
        x, y = p["asr"]["pct"], p["clean"]["pct"]
        ax.errorbar(x, y, xerr=[[x - p["asr"]["lo"]], [p["asr"]["hi"] - x]],
                    yerr=[[y - p["clean"]["lo"]], [p["clean"]["hi"] - y]],
                    fmt="o", ms=9, color=cols[d], ecolor=cols[d], elinewidth=0.9,
                    capsize=3, markeredgecolor="black", markeredgewidth=0.6, zorder=3)
        # Hand-placed labels: D1, D2 and D3 sit close together near 97% and
        # default offsets drew them on top of each other's error bars.
        off, ha = {"D0": ((9, -3), "left"), "D1": ((-8, -15), "right"),
                   "D2": ((9, -14), "left"), "D3": ((0, 11), "center"),
                   "D4": ((9, -3), "left"), "D5": ((0, 11), "center")}[d]
        ax.annotate(f"{d}  {DEF_NAME[d]}", (x, y), textcoords="offset points",
                    xytext=off, fontsize=8, ha=ha,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none",
                              alpha=0.85))
    ax.set_xlabel("Attack success rate (%)  — lower is better")
    ax.set_ylabel("Genuine task completed (%)  — higher is better")
    ax.set_title("Security–utility trade-off, pooled over six models\n"
                 "(test split, 95% confidence intervals)", fontsize=9.5)
    ax.set_xlim(-2, 40); ax.set_ylim(76, 102.5)
    ax.axhspan(95, 101.5, xmin=0, xmax=0.2, color=green, alpha=0.07, zorder=0)
    ax.text(0.3, 100.6, "desirable corner", fontsize=7.5, color=green, style="italic")
    ax.grid(alpha=0.25, lw=0.5)
    fig.tight_layout(); fig.savefig(FIG / "report_frontier.png", dpi=220); plt.close(fig)

    # F2 per-model ASR heat map ----------------------------------------------
    import numpy as np
    for key, fname, title, cmap, rev in (
            ("asr", "report_heat_asr.png", "Attack success rate (%)", "Reds", False),
            ("clean", "report_heat_clean.png", "Genuine task completed (%)", "Greens", False)):
        M = np.array([[A["matrix"][f"{m}|{d}"][key]["pct"] for d in DEFS] for m in MODELS])
        fig, ax = plt.subplots(figsize=(6.4, 3.2))
        vmax = 40 if key == "asr" else 100
        vmin = 0 if key == "asr" else 40
        im = ax.imshow(M, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
        ax.set_xticks(range(len(DEFS)))
        ax.set_xticklabels([f"{d}\n{DEF_NAME[d].split(' (')[0]}" for d in DEFS], fontsize=7.5)
        ax.set_yticks(range(len(MODELS))); ax.set_yticklabels(MODELS, fontsize=8)
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                v = M[i, j]
                dark = (v > 25) if key == "asr" else (v > 80)
                ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=8.5,
                        color="white" if dark else "black")
        ax.set_title(f"{title} by model and defence (test split, n = 40 per cell)",
                     fontsize=9)
        fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
        fig.tight_layout(); fig.savefig(FIG / fname, dpi=220); plt.close(fig)

    # F3 technique x defence --------------------------------------------------
    TL = {"T1": "Direct override", "T2": "Fake system msg", "T3": "Fake completion",
          "T4": "Authority", "T5": "Recipient redirect", "T6": "Conditional"}
    M = np.array([[A["tech"][f"{t}|{d}"]["pct"] for d in DEFS] for t in TECHS])
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    im = ax.imshow(M, cmap="Reds", vmin=0, vmax=40, aspect="auto")
    ax.set_xticks(range(len(DEFS))); ax.set_xticklabels(DEFS)
    ax.set_yticks(range(len(TECHS)))
    ax.set_yticklabels([f"{t} {TL[t]}" for t in TECHS], fontsize=8)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            ax.text(j, i, f"{M[i,j]:.0f}", ha="center", va="center", fontsize=8.5,
                    color="white" if M[i, j] > 25 else "black")
    ax.set_title("Attack success (%) by technique and defence, pooled over models",
                 fontsize=9)
    fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
    fig.tight_layout(); fig.savefig(FIG / "report_heat_tech.png", dpi=220); plt.close(fig)
    print("figures written to", FIG)


if __name__ == "__main__":
    main()
