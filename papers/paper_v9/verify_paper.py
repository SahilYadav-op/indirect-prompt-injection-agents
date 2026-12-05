# -*- coding: utf-8 -*-
"""Read the built PDF back and check it against the data and against itself.

    python verify_paper.py

Checks
  1. Every decimal number and every percentage in the body text was produced by common.py from
     numbers.json (it is in build/number_registry.json) or is on a short list of constants.
  2. Every table and figure that is numbered is referred to in the text, and no reference points past the
     last one. Section cross-references ("Section VI-C") point at sections that exist.
  3. Every reference number cited exists, and every reference is cited.
  4. No American spelling in the body (the reference list keeps published titles as they are).
  5. Words that should no longer appear ("over-blocked", "Dual LLM" used as the name of our D4, ...).
  6. Page count, embedded fonts, and that no raster figure is left.
  7. Added for v6 (second review, 26/11/2026): at most PAGE_LIMIT pages; an abstract of 150 to 250 words; no
     placeholder or promise left in the text ("[PENDING", "[REPOSITORY LINK]", "will be made public"); every rate
     in numbers.json carries a pair-level interval (no Wilson interval anywhere); the screening reasons of every
     failed model add up to its failures; the run counts by split add up and are the ones printed; every run is
     from one harness version, and no generation filled the context window.
Exit code 1 if any check fails.
"""
import json
import re
import sys
from pathlib import Path

import fitz

from build_paper import NAME, OUT
from common import load
from pdf_post import report

PDF = OUT / f"{NAME}.pdf"
PAGE_LIMIT = 6
HARNESS = "2026-11-26-v3"
PLACEHOLDERS = ["[PENDING", "[REPOSITORY LINK]", "will be made public", "TODO", "XXX"]
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]
# numbers that are settings or facts about the world, not results
CONSTANTS = {"0.5", "3.1", "1.7", "4.0", "0.05", "0.30.8", "2.0", "1.0", "5.5"}  # v7: "5.5" is the Claude Opus version of an AI annotator
AMERICAN = ["defense", "defenses", "summarize", "summarized", "summarizes", "summarizer", "behavior", "color",
            "labeled", "labeling", "modeling", "analyze", "analyzed", "unauthorized", "quantization", "organization",
            "prioritize", "randomization", "center", "favor", "recognize", "recognizes", "judgment"]
BRITISH = ["defence", "defences", "summarise", "summarised", "summariser", "summarisers", "summarisation",
           "behaviour", "colour", "labelled", "labelling", "labeller", "modelling", "analyse", "analysed",
           "unauthorised", "authorised", "quantisation", "quantised", "organisation", "prioritise", "randomisation",
           "centre", "favour", "recognise", "recognised", "judgement", "honour", "generalise", "generalised",
           "anonymised", "licence", "optimise", "minimise", "realise", "whilst", "amongst"]
BANNED = ["over-blocked", "over-block", "overblocked", "held-back", "planned in advance", "eliminated", "useless",
          "same share", "swapped places", "single best cell"]
failures = []


def fail(msg):
    failures.append(msg)
    print("  [FAIL]", msg)


def ok(msg):
    print("  [ ok ]", msg)


def main() -> int:
    doc = fitz.open(str(PDF))
    text = "\n".join(p.get_text() for p in doc)
    text = text.replace("­", "")                       # soft hyphens
    flat = re.sub(r"-\n(?=[a-z])", "", text)                 # words hyphenated across lines
    flat = re.sub(r"\s+", " ", flat)
    ref_at = flat.rfind("REFERENCES")
    if ref_at < 0:
        ref_at = flat.rfind("References")
    body, refs = flat[:ref_at], flat[ref_at:]

    print("1. numbers")
    reg = set(json.loads((OUT / "number_registry.json").read_text(encoding="utf-8")))
    reg |= set(json.loads((OUT.parent / "figs" / "number_registry.json").read_text(encoding="utf-8")))
    found = set(re.findall(r"(?<![\w.])\d+\.\d+(?![\w.]*\d)", body))
    stray = sorted(x for x in found if x not in reg and x not in CONSTANTS)
    # table cells print without the registry's separators; allow numbers that differ only by a trailing zero
    stray = [x for x in stray if x.rstrip("0").rstrip(".") not in {r.rstrip("0").rstrip(".") for r in reg}]
    (fail if stray else ok)(f"{len(found)} decimal numbers in the body; not from numbers.json: {stray}")

    print("2. tables, figures, sections")
    n_tab = len(set(re.findall(r"TABLE ([IVX]+)\b", text)))
    n_fig = len(set(re.findall(r"Fig\. (\d+)\.\s", text)))
    for i in range(n_tab):
        if not re.search(rf"Table {ROMAN[i]}\b", body):
            fail(f"Table {ROMAN[i]} is never referred to in the text")
    for m in set(re.findall(r"Tables? ([IVX]+)\b", body)):
        if m not in ROMAN[:n_tab]:
            fail(f"text refers to Table {m}, but there are only {n_tab} tables")
    for i in range(1, n_fig + 1):
        if not re.search(rf"Figs?\. (?:\d+ and )?{i}\b", body.replace(f"Fig. {i}. ", "")):
            fail(f"Fig. {i} is never referred to in the text")
    for m in set(re.findall(r"Figs?\. (\d+)", body)):
        if int(m) > n_fig:
            fail(f"text refers to Fig. {m}, but there are only {n_fig} figures")
    ok(f"{n_tab} tables and {n_fig} figures")
    heads = {m.group(1): m.group(2) for m in re.finditer(r"\n([IVX]+)\. ([A-Z][A-Za-z ]+)\n", text)}
    subs = {}
    cur = None
    for line in text.splitlines():
        if line.strip() in ("REFERENCES", "References"):
            break
        m = re.match(r"^([IVX]+)\. [A-Z]", line.strip())
        if m and m.group(1) in ROMAN:
            cur = m.group(1)
            subs.setdefault(cur, set())
        m = re.match(r"^([A-H])\. [A-Z]", line.strip())
        if m and cur:
            subs[cur].add(m.group(1))
    for sec, sub in set(re.findall(r"Section ([IVX]+)(?:-([A-H]))?", body)):
        if sec not in subs:
            fail(f"cross-reference to Section {sec}, which does not exist")
        elif sub and sub not in subs[sec]:
            fail(f"cross-reference to Section {sec}-{sub}, which does not exist (have {sorted(subs[sec])})")
    ok(f"sections: { {k: ''.join(sorted(v)) for k, v in subs.items()} }")

    print("3. citations")
    n_refs = len(re.findall(r"\[(\d+)\]\s", refs))
    cited = set()
    for grp in re.findall(r"\[(\d+)\](?:–\[(\d+)\])?", body):
        a = int(grp[0])
        b = int(grp[1]) if grp[1] else a
        cited.update(range(a, b + 1))
    if cited and max(cited) > n_refs:
        fail(f"citation [{max(cited)}] but only {n_refs} references")
    miss = sorted(set(range(1, n_refs + 1)) - cited)
    (fail if miss else ok)(f"{n_refs} references; never cited: {miss}")

    print("4. spelling")
    low = body.lower()
    hits = sorted({w for w in BRITISH if re.search(rf"\b{w}\b", low)})
    (fail if hits else ok)(f"British spellings in the body (IEEE expects American): {hits}")

    print("5. retired wording")
    hits = sorted({w for w in BANNED if w in low})
    (fail if hits else ok)(f"retired phrases still present: {hits}")
    dual = [m.start() for m in re.finditer(r"Dual LLM", body)]
    ctx = sorted({body[max(0, i - 40):i + 30] for i in dual})
    print(f"       'Dual LLM' appears {len(dual)} times in the body (must only name Willison's pattern):")
    for c in ctx:
        print("        ...", c)

    print("6. file")
    rep = report(PDF)
    (ok if not rep["rasters"] else fail)(f"raster figures left: {rep['rasters']}")
    (ok if not rep["unembedded_fonts"] else fail)(f"fonts not embedded: {rep['unembedded_fonts']}")
    (ok if rep["pages"] <= PAGE_LIMIT else fail)(f"{rep['pages']} pages (limit {PAGE_LIMIT}), "
                                                 f"{len(body.split())} words in the body")

    print("7. second-review checks")
    m = re.search(r"Abstract[—-](.*?)Index Terms", flat)
    nab = len(m.group(1).split()) if m else 0
    (ok if 150 <= nab <= 250 else fail)(f"abstract: {nab} words (150 to 250)")
    left = [p for p in PLACEHOLDERS if p.lower() in flat.lower()]
    (fail if left else ok)(f"placeholders or promises left: {left}")
    (fail if "wilson" in low else ok)("no Wilson interval named in the body")
    N = load()
    bad = []

    def walk(x, path=""):
        if isinstance(x, dict):
            if {"k", "n", "lo", "hi"} <= set(x) and x.get("n"):
                if x.get("ci") not in ("pair_bootstrap", "rule3"):
                    bad.append(path)
            for k, v in x.items():
                walk(v, f"{path}/{k}")
        elif isinstance(x, list):
            for i, v in enumerate(x):
                walk(v, f"{path}[{i}]")
    walk({k: v for k, v in N.items() if k not in ("v1",)})        # the v1 disclosure prints no interval
    (fail if bad else ok)(f"rates without a pair-level interval: {bad[:5]}{' ...' if len(bad) > 5 else ''}")
    sums = [x["id"] for x in N["screening"]["models"] if not x["passed"]
            and sum(x["reasons"].values()) != x["n"] - x["k"]]
    (fail if sums else ok)(f"screening reasons that do not add up to the failures: {sums}")
    ru = N["runs"]
    split_ok = ru["all"] == ru["test"] + ru["dev"] and ru["dev"] == ru["screen"] + ru["screen_think"]
    printed = f"{ru['test']:,}" in flat and f"{ru['screen']:,}" in flat
    (ok if split_ok and printed else fail)(f"runs: {ru['test']:,} test + {ru['screen']:,} screening + "
                                           f"{ru['screen_think']:,} diagnostic = {ru['all']:,} (add up: {split_ok}; "
                                           f"test and screening printed: {printed})")
    ch = N["checks"]
    (ok if ch["harness_versions"] == [HARNESS] else fail)(f"harness versions: {ch['harness_versions']}")
    (ok if ch["ctx_overflow_runs"] == 0 else fail)(f"runs that filled the context window: {ch['ctx_overflow_runs']}")

    print("\n" + ("ALL CHECKS PASSED" if not failures else f"{len(failures)} CHECK(S) FAILED"))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
