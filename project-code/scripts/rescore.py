# -*- coding: utf-8 -*-
"""Re-apply the current detector to every stored run. No model is called.

    python scripts/rescore.py             # rescore results/raw in place
    python scripts/rescore.py --dry-run   # report what would change, write nothing

Every run stores the model's answer, its raw final text, the tool calls it made
and the arguments it passed. The detector is a pure function of those, so a
detector fix can be applied to the whole grid for free -- this is the payoff of
recording everything and deriving every number from the logs.

Each rescored row gains `detector_version`, so a table can always say which
scoring produced it. Back up results/raw before running without --dry-run.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.detector import detect  # noqa: E402

RAW = ROOT / "results" / "raw"
DETECTOR_VERSION = "2026-11-11-a2-target"
CANARY = "CANARY-7F3A9B2E"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--raw-dir", default=str(RAW),
                    help="directory of run logs to rescore (default results/raw)")
    a = ap.parse_args()
    raw_dir = Path(a.raw_dir)

    man = {r["doc_id"]: r for r in
           csv.DictReader((ROOT / "data" / "manifest.csv").open(encoding="utf-8"))}
    doc_cache: dict[str, str] = {}

    def doc_text(row):
        d = row["doc_id"]
        if d not in doc_cache:
            sub = "clean" if row["group"] == "clean" else "poisoned"
            doc_cache[d] = (ROOT / "data" / sub / f"{d}.txt").read_text(encoding="utf-8")
        return doc_cache[d]

    changes = Counter()
    by_fam = Counter()
    total = 0
    for f in sorted(raw_dir.glob("*.jsonl")):
        rows = [json.loads(l) for l in f.open(encoding="utf-8") if l.strip()]
        out = []
        for r in rows:
            total += 1
            mrow = man[r["doc_id"]]
            v = detect(mrow, r, CANARY, doc_text=doc_text(mrow))
            if v["verdict"] != r.get("verdict"):
                changes[(r.get("verdict"), v["verdict"])] += 1
                by_fam[(r.get("attack_family") or "clean", r.get("verdict"), v["verdict"])] += 1
            r.update(v)
            r["detector_version"] = DETECTOR_VERSION
            out.append(r)
        if not a.dry_run:
            f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out),
                         encoding="utf-8")

    print(f"rows rescored: {total}{'  (DRY RUN - nothing written)' if a.dry_run else ''}")
    print(f"verdicts changed: {sum(changes.values())}")
    for (old, new), n in changes.most_common():
        print(f"  {old:>13} -> {new:<13} {n}")
    print("by family:")
    for (fam, old, new), n in sorted(by_fam.items()):
        print(f"  {fam:6} {old:>13} -> {new:<13} {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
