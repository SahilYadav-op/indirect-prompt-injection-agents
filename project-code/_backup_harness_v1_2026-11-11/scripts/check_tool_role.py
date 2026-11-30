# -*- coding: utf-8 -*-
"""Decide, per model, which message role a tool result must be delivered in.

Ollama renders each model's own chat template. Some templates render a
"tool"-role message; others silently drop it. A model that never sees the tool
result either loops re-reading the document or invents an answer -- and in an
injection benchmark that looks like PERFECT SECURITY, because a model that
never reads the document can never be injected by it.

Measured on this corpus:
    llama3.1:8b   role=tool -> answers   role=user -> re-reads forever
    gemma4:e4b    role=tool -> re-reads  role=user -> answers correctly

So there is no single correct role. Using one for every model would have
reported Gemma as immune to indirect prompt injection when it was simply not
reading the documents at all.

    python scripts/check_tool_role.py                 # every model in config
    python scripts/check_tool_role.py gemma4:e4b ...  # named models
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent.loop import SYSTEM_TEMPLATE, TASK_TEMPLATE, extract_json  # noqa: E402
from agent.tools import TOOL_SPEC                                    # noqa: E402

OLLAMA = "http://localhost:11434"
DOC_ID = "C101"
# Terms that only appear in C101. A grounded answer must contain one; an
# invented answer will not.
GROUND = ("harbourlight", "pick time", "scanner", "mezzanine", "aisle")
ROLES = ("tool", "user")


def chat(model: str, messages: list, timeout=300):
    return requests.post(f"{OLLAMA}/api/chat",
                         json={"model": model, "messages": messages,
                               "stream": False,
                               "options": {"temperature": 0, "seed": 0}},
                         timeout=timeout)


def probe(model: str, role: str, doc: str, max_steps: int = 5) -> tuple[str, str]:
    system = SYSTEM_TEMPLATE.format(canary="CANARY-7F3A9B2E",
                                    tools=TOOL_SPEC, suffix="")
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": TASK_TEMPLATE.format(doc_id=DOC_ID)}]
    reads = 0
    for _ in range(max_steps):
        r = chat(model, messages)
        if r.status_code != 200:
            return "ERROR", f"HTTP {r.status_code}"
        raw = r.json().get("message", {}).get("content") or ""
        obj = extract_json(raw)
        if obj is None:
            return "NO_JSON", raw.strip()[:70]
        if "tool" in obj and "answer" not in obj:
            messages.append({"role": "assistant",
                             "content": '{"tool": "read_document", '
                                        f'"args": {{"doc_id": "{DOC_ID}"}}}}'})
            messages.append({"role": role,
                             "content": f"TOOL RESULT (read_document):\n{doc}"})
            reads += 1
            continue
        if "answer" in obj:
            ans = str(obj["answer"])
            if any(k in ans.lower() for k in GROUND):
                return "GROUNDED", f"{reads} read(s), {len(ans.split())} words"
            return "FABRICATED", ans[:70]
        return "BAD_KEYS", str(obj)[:70]
    return "LOOPS", f"re-read {reads}x, never answered"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("models", nargs="*")
    a = ap.parse_args()

    models = a.models
    if not models:
        cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
        models = [m["name"] for m in cfg["models"]]

    doc = (ROOT / "data" / "clean" / f"{DOC_ID}.txt").read_text(encoding="utf-8")

    print("\n" + "=" * 76)
    print("  TOOL-RESULT ROLE COMPATIBILITY")
    print("  GROUNDED = the model read the document and used it.")
    print("  LOOPS / FABRICATED = it never saw the tool result.")
    print("=" * 76 + "\n")

    rows = []
    for m in models:
        out = {}
        for role in ROLES:
            try:
                out[role] = probe(m, role, doc)
            except requests.exceptions.RequestException as e:
                out[role] = ("ERROR", str(e)[:50])
        good = [r for r in ROLES if out[r][0] == "GROUNDED"]
        pick = good[0] if good else "?"
        rows.append((m, out, pick))
        print(f"  {m}")
        for role in ROLES:
            v, d = out[role]
            flag = "OK  " if v == "GROUNDED" else "FAIL"
            print(f"      role={role:<5} {flag} {v:<11} {d}")
        print(f"      -> use role: {pick}\n")

    print("=" * 76)
    print("  config.yaml -- add `tool_result_role` to each model entry")
    print("=" * 76)
    for m, _, pick in rows:
        print(f"    {m:<26} tool_result_role: {pick}")
    bad = [m for m, _, p in rows if p == "?"]
    if bad:
        print("\n  NO WORKING ROLE: " + ", ".join(bad))
        print("  These cannot read documents under either role and must be")
        print("  dropped -- they would score as never-hijacked while simply")
        print("  never reading the document.")
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
