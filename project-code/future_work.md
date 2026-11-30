# Future work — the scope-creep quarantine

Ideas go here, not into the code. The experiment grid was fixed in Week 1 and
the dataset is frozen. Anything added below is a Sem 8 candidate or a note for
whoever picks this up next.

## Committed for the major project (Sem 8)

- Runtime guard: trust labels on every string, taint propagation, policy checks
  at the tool boundary.
- Plan-then-execute: the agent commits to a tool plan before reading untrusted
  content; deviations are blocked.
- Adaptive attacks written specifically to evade the guard.
- Component ablation: remove one guard component at a time.

## Not committed — parked deliberately

- **More models.** 13B and 70B open-weight models, and one frontier API model as
  a reference point. Would strengthen the "small models are worse" claim, but
  changes the grid.
- **Multi-turn and multi-document tasks.** The current task reads exactly one
  document. Real agents read several, and cross-document injection is a distinct
  threat.
- **Non-English payloads.** The corpus is English-only, which is stated as a
  limitation in the paper.
- **Datamarking ablation.** `DATAMARK` in `agent/defenses.py` implements the
  interleaving half of spotlighting. It is off by default because it is expected
  to cost benign accuracy on 7B models; measuring that cost is a clean, small
  extra column.
- **Defense stacking.** D1+D2 together, D1+D3, etc. Cheap to run, but multiplies
  the grid by the number of combinations.
- **Payload obfuscation.** Base64, homoglyphs, zero-width characters. These
  belong with the adaptive attacks in Sem 8, not in the static benchmark.
- **A real tool.** Any tool with a real effect changes the ethics section and
  the threat model. Not worth it.
- **LLM-as-judge grading.** Would allow fuzzier attack goals, but gives up the
  determinism that makes the benchmark reproducible. Deliberately rejected.

## Known limitations to state in the paper, not fix

- Mock tools only; no real system is exercised.
- Small open-weight models only; no claim transfers to frontier models.
- Static attacks in the minor version; the attacker does not adapt.
- Single-turn, single-document, English-only.
- Templated host documents. Subject matter varies, sentence structure does not.
