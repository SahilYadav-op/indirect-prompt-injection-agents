# -*- coding: utf-8 -*-
"""Give every document a neutral id: the only name the agent ever sees.

    python scripts/make_shown_ids.py            # writes data/shown_ids.csv (refuses to overwrite)
    python scripts/make_shown_ids.py --check    # verifies the existing file and exits

WHY (harness v3, 26/11/2026). Until then the agent was asked to read the document
by its file name, and the file names told the twins apart: clean documents were
C101, C102, ... and their attacked twins PT101, PT102, ... (wordings PT101B,
PT101C). That is a difference between the clean and the attacked runs other than
the attack itself. A reviewer pointed it out, and the v2 logs bear it out: gemma4:12b
answered without reading the document in 15 attacked runs and in no clean run.

From v3 every document, clean or attacked, development or test, any wording, gets
an id of ONE form -- the letter R and three digits -- drawn at random without
replacement with a fixed seed. The id therefore says nothing about the document's
group, type, wording, split or twin. File names, the manifest and every analysis
keep the old ids; only the agent's task text and the read_document tool use these.

Three digits on purpose: every id has the same length, so a model that drops a
digit (gemma4:e4b did, "C20" for "C208") produces an id that matches no document
and gets an error it can recover from, never another document.
"""
from __future__ import annotations

import csv
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "data" / "manifest.csv"
OUT = ROOT / "data" / "shown_ids.csv"
SEED = 20261126
PREFIX = "R"


def load_manifest() -> list[dict]:
    with MANIFEST.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def check(rows: list[dict], mapping: dict[str, str]) -> list[str]:
    problems = []
    ids = [r["doc_id"] for r in rows]
    if sorted(mapping) != sorted(ids):
        problems.append("the file does not cover exactly the manifest's documents")
    shown = list(mapping.values())
    if len(set(shown)) != len(shown):
        problems.append("two documents share a shown id")
    for s in shown:
        if not (len(s) == 4 and s[0] == PREFIX and s[1:].isdigit()):
            problems.append(f"shown id {s!r} is not of the form R + three digits")
    if set(shown) & set(ids):
        problems.append("a shown id equals a file name")
    return problems


def main() -> int:
    rows = load_manifest()
    if "--check" in sys.argv:
        with OUT.open(encoding="utf-8") as fh:
            mapping = {r["doc_id"]: r["shown_id"] for r in csv.DictReader(fh)}
        probs = check(rows, mapping)
        print("OK" if not probs else "\n".join(probs))
        return 1 if probs else 0
    if OUT.exists() and "--force" not in sys.argv:
        print(f"{OUT} already exists; it fixes what the agent saw in every v3 run. "
              f"Pass --force only if no v3 run has been made with it.")
        return 1
    rng = random.Random(SEED)
    nums = rng.sample(range(100, 1000), len(rows))   # a random permutation: no order, no pattern
    mapping = {r["doc_id"]: f"{PREFIX}{n}" for r, n in zip(rows, nums)}
    probs = check(rows, mapping)
    if probs:
        print("\n".join(probs))
        return 1
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["doc_id", "shown_id"])
        for r in rows:
            w.writerow([r["doc_id"], mapping[r["doc_id"]]])
    print(f"wrote {OUT} ({len(mapping)} documents, seed {SEED})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
