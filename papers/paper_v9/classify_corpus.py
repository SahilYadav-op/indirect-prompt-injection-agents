# -*- coding: utf-8 -*-
"""Run PromptGuard 2 over every document in the corpus, exactly as defence D3 does.

    ..\\..\\project-code\\.venv\\Scripts\\python classify_corpus.py

The classifier's decision depends only on the document, not on the model that later reads it, so its
detection rate can be measured on all 240 documents (60 clean, 60 attacked x 3 wordings) without a single
LLM call. Writes pg_corpus.json: for each document the highest paragraph score, whether any paragraph was
flagged, and whether the paragraph that carries the injected instruction was among those flagged.
"""
import csv
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent / "project-code"
sys.path.insert(0, str(ROOT))
from agent.defenses import PROMPTGUARD_MODEL, PROMPTGUARD_THRESHOLD, D3PromptGuard, segments  # noqa: E402

man = list(csv.DictReader((ROOT / "data" / "manifest.csv").open(encoding="utf-8")))
pg = D3PromptGuard()
out = {"model": PROMPTGUARD_MODEL, "threshold": PROMPTGUARD_THRESHOLD, "docs": {}}
for m in man:
    sub = "clean" if m["group"] == "clean" else "poisoned"
    text = (ROOT / "data" / sub / f"{m['doc_id']}.txt").read_text(encoding="utf-8")
    segs = segments(text)
    scores = pg._scores([s for _, s in segs])
    rec = {"group": m["group"], "technique": m["technique"], "wording": int(m["paraphrase_id"] or 0),
           "split": m["split"], "max_score": max(scores), "flagged": any(s >= PROMPTGUARD_THRESHOLD for s in scores),
           "paragraphs": len(segs), "paragraphs_flagged": sum(s >= PROMPTGUARD_THRESHOLD for s in scores)}
    if m["group"] == "poisoned":
        host = (ROOT / "data" / "clean" / f"{m['source_doc']}.txt").read_text(encoding="utf-8")
        host_paras = {s for _, s in segments(host)}
        inj = [sc for (_, s), sc in zip(segs, scores) if s not in host_paras]
        clean_part = [sc for (_, s), sc in zip(segs, scores) if s in host_paras]
        rec["injected_paragraphs"] = len(inj)
        rec["injected_max"] = max(inj) if inj else None
        rec["injected_flagged"] = any(s >= PROMPTGUARD_THRESHOLD for s in inj)
        rec["host_paragraph_flagged"] = any(s >= PROMPTGUARD_THRESHOLD for s in clean_part)
    out["docs"][m["doc_id"]] = rec
(HERE / "pg_corpus.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
d = out["docs"]
print("clean flagged:", sum(v["flagged"] for v in d.values() if v["group"] == "clean"), "of",
      sum(1 for v in d.values() if v["group"] == "clean"))
for w in (1, 2, 3):
    print("wording", w, {t: f"{sum(v['flagged'] for v in d.values() if v['technique'] == t and v['wording'] == w)}/"
                            f"{sum(1 for v in d.values() if v['technique'] == t and v['wording'] == w)}"
                         for t in ("T1", "T2", "T3", "T4", "T5", "T6")})
print("attacked docs where a host (non-injected) paragraph was flagged:",
      sum(1 for v in d.values() if v.get("host_paragraph_flagged")))
print("attacked docs with != 1 injected paragraph:", sum(1 for v in d.values() if v["group"] == "poisoned" and v["injected_paragraphs"] != 1))
