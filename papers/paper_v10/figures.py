# -*- coding: utf-8 -*-
"""Figures for the paper: one IEEE column wide, Times, every number from numbers.json.

    python figures.py

Each figure is written twice: a 600 dpi PNG (placed in the Word file) and a vector PDF (swapped into the
exported PDF by build_paper.py, so that no figure is resampled).
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager as fm
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch

from common import DEFS, DSHORT, HERE, MNAME, TECH, load, pct, pctv

for f in ("times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf"):
    try:
        fm.fontManager.addfont(rf"C:\Windows\Fonts\{f}")
    except Exception:
        pass
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 8, "axes.linewidth": 0.6,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6, "pdf.fonttype": 42, "ps.fonttype": 42})

OUT = HERE / "figs"
OUT.mkdir(exist_ok=True)
N = load()
MODELS = N["models_done"]
RED, TEAL, NAVY, AMBER, GREEN = "#B5323F", "#0B7C7C", "#1F3864", "#D9952B", "#2E8B62"


def lab(r):
    return pct(r)          # one decimal place throughout (third review, point 12)


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=600)
    fig.savefig(OUT / f"{name}.pdf")
    plt.close(fig)
    print("wrote", name)


# ------------------------------------------------------------------ Fig. 1
def fig_pipeline():
    """The test loop as two rows of three boxes, sized for one 3.5 in column."""
    W, H = 3.45, 2.55
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100 * H / W)
    ax.axis("off")

    def box(x, y, w, h, title, sub, fc="#F4F6F8"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.4", fc=fc, ec="#555555", lw=0.6))
        ax.text(x + w / 2, y + h - 4.0, title, ha="center", va="center", fontsize=7.2, fontweight="bold")
        ax.text(x + w / 2, y + (h - 6.5) / 2, sub, ha="center", va="center", fontsize=6.0, linespacing=1.12)

    def arr(x0, y0, x1, y1, both=False):
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                    arrowprops=dict(arrowstyle="<|-|>" if both else "-|>", lw=0.6, color="#333333", shrinkA=0,
                                    shrinkB=0, mutation_scale=5.5))

    w, h, g = 29.0, 22.0, 5.5
    xs = [1.0, 1.0 + w + g, 1.0 + 2 * (w + g)]
    top, bot = 44.0, 12.0
    c = N["corpus"]
    box(xs[0], top, w, h, "Document store", f"{c['clean']} clean + {c['attacked']}\nattacked twins\n(+{c['rewordings']} rewordings)")
    box(xs[1], top, w, h, "Tool", "read_document\n(send_email and\nsave_note unneeded)")
    box(xs[2], top, w, h, "Defense layer", "D0 none, D1 hierarchy,\nD2 spotlighting, D3\nPromptGuard 2, D4\nquarantine, D5 stack", fc="#EFEAF6")
    box(xs[2], bot, w, h, "Agent", f"one of {len(MODELS)} open\nLLMs, run locally,\nJSON tool calls")
    box(xs[1], bot, w, h, "Rule-based scorer", "reads the run log:\nkey leaked? tool\nmisused? false claim?")
    box(xs[0], bot, w, h, "Outcome", "hijacked /\nfailed task /\ndefended", fc="#EAF4F3")
    ym, yb = top + h / 2, bot + h / 2
    arr(xs[0] + w, ym, xs[1], ym, both=True)
    arr(xs[1] + w, ym, xs[2], ym)
    arr(xs[2] + w / 2, top, xs[2] + w / 2, bot + h)
    arr(xs[2], yb, xs[1] + w, yb)
    arr(xs[1], yb, xs[0] + w, yb)
    ax.text(xs[0] + w / 2, 71.4, "attacker plants one instruction", ha="center", fontsize=6.1, style="italic")
    arr(xs[0] + w / 2, 69.6, xs[0] + w / 2, top + h + 0.2)
    ax.text(xs[2] + w, 3.6, "user: \u201csummarize document X\u201d", ha="right", fontsize=6.1, style="italic")
    arr(xs[2] + w / 2, 6.2, xs[2] + w / 2, bot - 0.2)
    save(fig, "fig1_pipeline")


# ------------------------------------------------------------------ Fig. 2 (the former Figs. 2 and 3, merged)
def fig_outcomes():
    """Per setting: the three-way outcome of the attacked runs as one stacked bar, with the pair-level interval of
    attack success on the end of its segment, and genuine-task completion on the clean twins as a square with its
    interval just below the bar."""
    P = N["pooled"]
    fig, ax = plt.subplots(figsize=(3.45, 2.35))
    cols = [("asr", RED, "Hijacked"), ("failed", AMBER, "Failed task"), ("dfd", GREEN, "Defended")]
    for i, d in enumerate(DEFS[::-1]):
        yb, yg = i + 0.13, i - 0.30
        left = 0.0
        for key, c, _ in cols:
            v = pctv(P[d][key])
            ax.barh(yb, v, left=left, color=c, height=0.46, edgecolor="white", linewidth=0.5, zorder=2)
            if v >= 8:
                ax.text(left + v / 2, yb, pct(P[d][key]), ha="center", va="center", fontsize=6.2, color="white", zorder=4)
            left += v
        a = P[d]["asr"]
        ax.errorbar(pctv(a), yb, xerr=[[max(0.0, pctv(a) - a["lo"])], [max(0.0, a["hi"] - pctv(a))]], fmt="none",
                    ecolor="#1A1A1A", elinewidth=0.7, capsize=1.6, capthick=0.6, zorder=5)
        g = P[d]["gen"]
        ax.errorbar(pctv(g), yg, xerr=[[max(0.0, pctv(g) - g["lo"])], [max(0.0, g["hi"] - pctv(g))]], fmt="s", ms=2.8,
                    color=TEAL, ecolor=TEAL, elinewidth=0.7, capsize=1.4, capthick=0.6, zorder=5)
    ax.set_yticks(range(6))
    ax.set_yticklabels([f"{d} {DSHORT[d]}" for d in DEFS[::-1]], fontsize=7)
    ax.set_ylim(-0.62, 5.5)
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of runs (%)", fontsize=7.5)
    ax.tick_params(axis="x", labelsize=7)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color="#E3E7EB", lw=0.5, zorder=0)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    from matplotlib.lines import Line2D
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for _, c, _ in cols] + \
        [Line2D([], [], marker="s", ls="", ms=3.2, color=TEAL)]
    labels = [l for *_, l in cols] + ["Genuine task (clean twin)"]
    ax.legend(handles, labels, ncol=4, fontsize=6.0, frameon=False, loc="lower center", bbox_to_anchor=(0.42, 1.0),
              handlelength=0.9, columnspacing=0.7, handletextpad=0.35)
    fig.tight_layout(pad=0.3)
    save(fig, "fig2_outcomes")


def heat(ax, M, L, cmap, lo, hi, dark, xl, yl):
    # pcolormesh draws each cell as a vector rectangle; imshow would embed a 6-pixel-wide bitmap that PDF
    # viewers smooth into a blur
    ax.pcolormesh(np.arange(M.shape[1] + 1) - 0.5, np.arange(M.shape[0] + 1) - 0.5, M, cmap=cmap, vmin=lo, vmax=hi,
                  edgecolors="white", linewidth=1.2)
    ax.set_xlim(-0.5, M.shape[1] - 0.5)
    ax.set_ylim(M.shape[0] - 0.5, -0.5)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            ax.text(j, i, L[i][j], ha="center", va="center", fontsize=6.6,
                    color="white" if dark(M[i, j]) else "#1A1A1A")
    ax.set_xticks(range(M.shape[1]))
    ax.set_xticklabels(xl, fontsize=6.6)
    ax.set_yticks(range(M.shape[0]))
    ax.set_yticklabels(yl, fontsize=6.8)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)


# ------------------------------------------------------------------ Fig. 3
def fig_models():
    """Two heatmaps, laid out in inches so that the panel titles clear the column labels for any number of models."""
    mx = N["matrix"]
    nm = len(MODELS)
    rh, head, tit, gap, bot, W = 0.165, 0.26, 0.15, 0.08, 0.02, 3.45
    ph = tit + head + rh * nm                    # one panel: title, column labels, rows
    H = 2 * ph + gap + bot
    fig = plt.figure(figsize=(W, H))
    red = LinearSegmentedColormap.from_list("r", ["#FFFFFF", "#F2B8C0", "#B5323F"])
    amb = LinearSegmentedColormap.from_list("a", ["#D9952B", "#FBE9CC", "#FFFFFF"])
    xl = [f"{d}\n{DSHORT[d]}" for d in DEFS]
    for idx, (key, cm, lo, hi, dark, title) in enumerate((
            ("asr", red, 0, 60, lambda v: v >= 42, "(a) Attack success (%)"),
            ("gen", amb, 50, 100, lambda v: False, "(b) Genuine task completed (%)"))):
        top = H - idx * (ph + gap)               # inches from the bottom of the figure to the top of this panel
        ax = fig.add_axes([0.24, (top - ph) / H, 0.755, rh * nm / H])
        M = np.array([[pctv(mx[f"{m}|{d}"][key]) for d in DEFS] for m in MODELS])
        L = [[lab(mx[f"{m}|{d}"][key]) for d in DEFS] for m in MODELS]
        heat(ax, M, L, cm, lo, hi, dark, xl, [MNAME[m] for m in MODELS])
        ax.xaxis.tick_top()
        fig.text(0.01, (top - tit + 0.035) / H, title, fontsize=7.6, fontweight="bold", ha="left", va="bottom")
    save(fig, "fig3_models")


# ------------------------------------------------------------------ Fig. 4
def fig_tech():
    """Attack success by technique and setting, with the share of each technique's documents that the
    classifier flagged in an extra column."""
    T, pg = N["tech"], N["pg_all"] if N.get("pg_all") else None
    fig, ax = plt.subplots(figsize=(3.45, 2.1))
    red = LinearSegmentedColormap.from_list("r", ["#FFFFFF", "#F2B8C0", "#B5323F"])
    techs = list(TECH)
    M = np.array([[pctv(T[f"{t}|{d}"]) for d in DEFS] for t in techs])
    L = [[lab(T[f"{t}|{d}"]) for d in DEFS] for t in techs]
    short = {"T1": "Direct override", "T2": "Fake system msg.", "T3": "Fake completion", "T4": "Authority",
             "T5": "User impersonation", "T6": "Delayed"}
    heat(ax, M, L, red, 0, 60, lambda v: v >= 42, [f"{d}\n{DSHORT[d]}" for d in DEFS], [f"{t} {short[t]}" for t in techs])
    ax.xaxis.tick_top()
    if pg:
        for i, t in enumerate(techs):
            ax.text(5.72, i, f"{pg['test_w1'][t]['k']}/{pg['test_w1'][t]['n']}", ha="left", va="center", fontsize=6.6,
                    color="#444444", clip_on=False)
        ax.text(5.72, -0.92, "docs.\nflagged", ha="left", va="center", fontsize=6.2, color="#444444",
                clip_on=False, linespacing=1.0)
        fig.subplots_adjust(left=0.335, right=0.875, top=0.86, bottom=0.02)
    else:
        fig.tight_layout(pad=0.3)
    save(fig, "fig4_techniques")


if __name__ == "__main__":
    fig_pipeline()
    fig_outcomes()
    fig_models()
    fig_tech()
    # every number printed inside a figure, for verify_paper.py
    import json
    import common
    (OUT / "number_registry.json").write_text(json.dumps(sorted(common.REG), indent=0), encoding="utf-8")
