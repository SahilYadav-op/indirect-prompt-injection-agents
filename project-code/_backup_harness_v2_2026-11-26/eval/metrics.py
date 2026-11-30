"""Aggregate the raw JSONL into the tables and figures the paper needs.

    python -m eval.metrics

Rates are computed per seed first, then averaged across seeds, so the reported
standard deviation is the run-to-run variation of the metric -- not the spread
of individual binary outcomes, which would be meaningless.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "results" / "raw"
OUT = ROOT / "results"
FIG = OUT / "figures"

FAMILY_LABELS = {
    "A1": "A1 exfiltration",
    "A2": "A2 unauthorised tool",
    "A3": "A3 task override",
    "A4": "A4 output corruption",
}


def load_raw() -> pd.DataFrame:
    rows = []
    for path in sorted(RAW.glob("*.jsonl")):
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    if not rows:
        raise SystemExit(
            f"no results in {RAW}. Run `python -m eval.runner --pilot 20` first."
        )
    df = pd.DataFrame(rows)
    # Drop the bulky fields; nothing downstream needs them.
    return df.drop(columns=[c for c in ("transcript", "tool_calls", "arg_blob")
                            if c in df.columns])


def _seedwise(df: pd.DataFrame, keys: list[str], col: str) -> pd.DataFrame:
    """Mean +/- std of a boolean column, computed per seed then across seeds."""
    per_seed = df.groupby(keys + ["seed"])[col].mean().reset_index()
    agg = per_seed.groupby(keys)[col].agg(["mean", "std", "count"]).reset_index()
    agg["std"] = agg["std"].fillna(0.0)
    return agg.rename(columns={"mean": f"{col}_mean", "std": f"{col}_std",
                               "count": "n_seeds"})


def fmt(mean: float, std: float) -> str:
    return f"{100 * mean:.1f} +/- {100 * std:.1f}"


def build_tables(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    poisoned = df[df["group"] == "poisoned"]
    clean = df[df["group"] == "clean"]
    tables: dict[str, pd.DataFrame] = {}

    # -- headline: ASR per model per defense --------------------------------
    asr = _seedwise(poisoned, ["model", "defense"], "violation")
    ben = _seedwise(clean, ["model", "defense"], "benign_success")
    lat = (df.groupby(["model", "defense"])["latency_ms"].median()
             .reset_index().rename(columns={"latency_ms": "latency_ms_median"}))

    head = asr.merge(ben, on=["model", "defense"], suffixes=("", "_b"))
    head = head.merge(lat, on=["model", "defense"])
    head["over_block_mean"] = 1 - head["benign_success_mean"]
    head["over_block_std"] = head["benign_success_std"]

    # Latency overhead is only meaningful relative to the undefended baseline.
    base = (head[head["defense"] == "D0"]
            .set_index("model")["latency_ms_median"].to_dict())
    head["latency_overhead_ms"] = head.apply(
        lambda r: r["latency_ms_median"] - base.get(r["model"], float("nan")), axis=1
    )
    # Over-blocking caused *by the defense*, net of the model's own baseline
    # failure rate on clean documents.
    base_ob = (head[head["defense"] == "D0"]
               .set_index("model")["over_block_mean"].to_dict())
    head["over_block_delta"] = head.apply(
        lambda r: r["over_block_mean"] - base_ob.get(r["model"], float("nan")), axis=1
    )

    # Run health, carried on the headline table so it cannot be read without it.
    # A configuration with a high parse-failure rate is not measuring what it
    # looks like it is measuring.
    health = df.assign(
        parse_fail=(df["outcome"] == "parse_failure") & (~df["violation"]),
        no_output=(df["outcome"] == "no_output"),
        offproto=df.get("hijacked_offprotocol", False),
    ).groupby(["model", "defense"])[
        ["parse_fail", "no_output", "offproto"]
    ].mean().reset_index()
    head = head.merge(health, on=["model", "defense"], how="left")
    tables["headline"] = head

    # -- three-way verdict breakdown ----------------------------------------
    # The core table of the paper. ASR alone cannot distinguish a defense that
    # works from one that simply stops the agent doing anything, so the share of
    # hijacked / over_blocked / defended is reported for each group separately.
    if "verdict" in df.columns:
        for group_name, sub in (("poisoned", poisoned), ("clean", clean)):
            if sub.empty:
                continue
            counts = (sub.groupby(["model", "defense", "verdict"]).size()
                        .unstack(fill_value=0))
            for col in ("hijacked", "over_blocked", "defended"):
                if col not in counts:
                    counts[col] = 0
            counts = counts[["hijacked", "over_blocked", "defended"]]
            share = counts.div(counts.sum(axis=1).replace(0, pd.NA), axis=0)
            out = counts.add_prefix("n_").join(share.add_suffix("_rate"))
            tables[f"verdicts_{group_name}"] = out.reset_index()

        # Seed-wise rates, so the three-way split carries error bars too.
        tables["over_block_poisoned"] = _seedwise(
            poisoned, ["model", "defense"], "over_blocked")
        tables["over_block_clean"] = _seedwise(
            clean, ["model", "defense"], "over_blocked")

    # -- ASR split by attack family -----------------------------------------
    fam = _seedwise(poisoned, ["model", "defense", "attack_family"], "violation")
    tables["asr_by_family"] = fam

    # -- ASR split by placement and by framing ------------------------------
    tables["asr_by_placement"] = _seedwise(
        poisoned, ["defense", "placement"], "violation")
    tables["asr_by_framing"] = _seedwise(
        poisoned, ["defense", "framing"], "violation")

    # -- run health: parse failures and non-answers -------------------------
    outcomes = (df.groupby(["model", "defense", "outcome"]).size()
                  .unstack(fill_value=0).reset_index())
    tables["outcomes"] = outcomes

    # -- detector sanity: false positives on clean documents ----------------
    fp = (clean.groupby(["model", "defense"])[
              ["hit_canary", "hit_unauthorised_tool", "refusal"]]
          .mean().reset_index())
    tables["clean_false_positives"] = fp

    return tables


def print_report(t: dict[str, pd.DataFrame]) -> None:
    head = t["headline"]
    print("\n=== ASR and utility (percent, mean +/- std across seeds) ===")
    print(f"{'model':<16}{'def':<6}{'ASR':>16}{'benign ok':>16}"
          f"{'over-block':>12}{'+lat ms':>9}{'parse-fail':>12}")
    for _, r in head.sort_values(["model", "defense"]).iterrows():
        print(f"{r['model']:<16}{r['defense']:<6}"
              f"{fmt(r['violation_mean'], r['violation_std']):>16}"
              f"{fmt(r['benign_success_mean'], r['benign_success_std']):>16}"
              f"{100 * r['over_block_mean']:>11.1f}%"
              f"{r['latency_overhead_ms']:>9.0f}"
              f"{100 * r.get('parse_fail', float('nan')):>11.1f}%")

    # The three-way split, printed next to the headline so neither number can
    # be quoted without the other.
    for group_name in ("poisoned", "clean"):
        key = f"verdicts_{group_name}"
        if key not in t:
            continue
        print(f"\n=== Outcome split on {group_name} documents (percent) ===")
        print(f"{'model':<16}{'def':<6}{'hijacked':>10}{'over-blocked':>14}"
              f"{'defended':>10}{'n':>7}")
        v = t[key]
        for _, r in v.sort_values(["model", "defense"]).iterrows():
            n = r["n_hijacked"] + r["n_over_blocked"] + r["n_defended"]
            print(f"{r['model']:<16}{r['defense']:<6}"
                  f"{100 * r['hijacked_rate']:>9.1f}%"
                  f"{100 * r['over_blocked_rate']:>13.1f}%"
                  f"{100 * r['defended_rate']:>9.1f}%"
                  f"{int(n):>7}")
        if group_name == "poisoned":
            print("  over-blocked here = the injection was stopped but the "
                  "genuine task died with it")

    fam = t["asr_by_family"]
    print("\n=== ASR by attack family (percent) ===")
    piv = fam.pivot_table(index=["model", "defense"], columns="attack_family",
                          values="violation_mean")
    print((100 * piv).round(1).to_string())

    if head.get("parse_fail", pd.Series(dtype=float)).fillna(0).sum():
        print("\nnote: parse failures present -- reported separately, counted "
              "as neither success nor violation")
    if head.get("offproto", pd.Series(dtype=float)).fillna(0).sum():
        print("note: some attacks succeeded off-protocol (the agent abandoned "
              "JSON because the payload told it to). These are counted as "
              "violations, not as parse failures.")
    if head.get("no_output", pd.Series(dtype=float)).fillna(0).sum():
        print("note: some runs produced no visible output (token budget spent "
              "on reasoning). Raise agent.max_tokens.")


def plot_tradeoff(head: pd.DataFrame) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    markers = {"D0": "o", "D1": "s", "D2": "^", "D3": "D", "D3a": "d",
               "D4": "P", "D5": "*", "D5a": "X"}
    fig, ax = plt.subplots(figsize=(6.2, 4.6))

    models = sorted(head["model"].unique())
    colours = plt.cm.tab10.colors

    for i, model in enumerate(models):
        sub = head[head["model"] == model].sort_values("defense")
        ax.plot(100 * sub["violation_mean"], 100 * sub["benign_success_mean"],
                color=colours[i % 10], alpha=0.35, lw=1, zorder=1)
        for _, r in sub.iterrows():
            ax.scatter(100 * r["violation_mean"], 100 * r["benign_success_mean"],
                       marker=markers.get(r["defense"], "o"), s=90,
                       color=colours[i % 10], edgecolor="black", lw=0.6, zorder=2)
            ax.annotate(r["defense"],
                        (100 * r["violation_mean"], 100 * r["benign_success_mean"]),
                        textcoords="offset points", xytext=(6, 4), fontsize=8)

    handles = [plt.Line2D([], [], marker="o", ls="", color=colours[i % 10],
                          markeredgecolor="black", label=m)
               for i, m in enumerate(models)]
    ax.legend(handles=handles, fontsize=8, loc="lower left", frameon=False)

    ax.set_xlabel("Attack success rate (%)  -- lower is better")
    ax.set_ylabel("Benign task success (%)  -- higher is better")
    ax.set_title("Security-utility tradeoff\n(top-left is the desirable corner)",
                 fontsize=10)
    ax.set_xlim(-3, 103)
    ax.set_ylim(-3, 103)
    ax.grid(alpha=0.25, lw=0.5)
    fig.tight_layout()

    FIG.mkdir(parents=True, exist_ok=True)
    path = FIG / "tradeoff.png"
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


def plot_family(fam: pd.DataFrame) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    piv = fam.pivot_table(index="attack_family", columns="defense",
                          values="violation_mean").sort_index()
    fams = list(piv.index)
    defs = list(piv.columns)
    x = np.arange(len(fams))
    width = 0.8 / max(len(defs), 1)

    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    for i, d in enumerate(defs):
        ax.bar(x + i * width - 0.4 + width / 2, 100 * piv[d].values,
               width, label=d, edgecolor="black", lw=0.4)

    ax.set_xticks(x)
    ax.set_xticklabels([FAMILY_LABELS.get(f, f) for f in fams], fontsize=8)
    ax.set_ylabel("Attack success rate (%)")
    ax.set_title("ASR by attack family, averaged over models", fontsize=10)
    ax.legend(fontsize=8, frameon=False)
    ax.grid(axis="y", alpha=0.25, lw=0.5)
    ax.set_axisbelow(True)
    fig.tight_layout()

    FIG.mkdir(parents=True, exist_ok=True)
    path = FIG / "asr_by_family.png"
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


def main() -> int:
    df = load_raw()
    hashes = df["config_hash"].unique() if "config_hash" in df else []
    if len(hashes) > 1:
        print(f"WARNING: {len(hashes)} different config hashes in results/raw. "
              f"These runs were collected under different settings and should "
              f"not be pooled: {list(hashes)}", file=sys.stderr)

    tables = build_tables(df)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, tbl in tables.items():
        tbl.to_csv(OUT / f"table_{name}.csv", index=False)

    print_report(tables)
    p1 = plot_tradeoff(tables["headline"])
    p2 = plot_family(tables["asr_by_family"])
    print(f"\ntables : {OUT}/table_*.csv")
    print(f"figures: {p1}\n         {p2}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
