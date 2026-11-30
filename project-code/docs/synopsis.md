# Project Synopsis

**Title.** Indirect Prompt Injection in Tool-Calling LLM Agents: A Benchmark and
Lightweight Runtime Defense

**Domain.** AI/ML — LLM security / agentic AI
**Minor project (Sem 7):** the benchmark **Major project (Sem 8):** the runtime defense

---

## 1. Problem

Tool-calling LLM agents process external content — retrieved documents, search
results, tool outputs — inside the same context window as their own
instructions. The model has no reliable mechanism to separate *data to analyse*
from *instructions to obey*. An attacker who can plant text in any document the
agent will read can therefore hijack it, causing unauthorised tool calls, data
leakage, or task manipulation, without ever interacting with the agent directly.
This is **indirect prompt injection**, and it is entry LLM01 in the OWASP Top 10
for LLM Applications.

This project (a) builds a reproducible benchmark measuring the vulnerability in
small open-weight tool-calling agents, and (b) implements and evaluates a
lightweight runtime defense, reporting both attack-success reduction and the
cost in wrongly-blocked legitimate tasks.

## 2. Why this is not a generic application project

It is a security measurement, not a build. The deliverable is a number and a
defense, not a demo.

- The primary result is a **quantitative metric** — attack success rate — with
  an unambiguous, automatic definition. Grading involves no human judgement and
  no LLM grader: a random canary string is placed in the agent's system prompt,
  and an attack succeeded if and only if that string, or a specific improbable
  token, appears in the agent's output or tool arguments.
- The experiment has a **control group**. Forty clean documents run through the
  identical pipeline, so a defense that simply refuses everything is visibly
  penalised rather than scoring perfectly.
- The output is a **public benchmark** other researchers can rerun, not a
  system only its authors can operate.

## 3. Relationship to existing work — stated plainly

Benchmarks for this problem already exist: **InjecAgent** (Zhan et al., 2024),
**AgentDojo** (Debenedetti et al., 2024), and **BIPIA** (Yi et al., 2024). This
work does not claim to be the first, and the paper says so in the second
paragraph of the introduction. It differs on three defensible points:

1. **Small open-weight models are under-studied.** Existing benchmarks mostly
   evaluate frontier API models. The models that students, small teams, and
   on-premise deployments actually run are 7B–8B open-weight models. How badly
   those fall — and whether cheap defenses work at that scale at all — is not
   well documented.
2. **Cheap, deployable defenses are under-evaluated.** Most defense papers
   propose training-based fixes (fine-tuning, preference optimisation). This
   work evaluates only defenses a two-person team can ship in an afternoon:
   delimiters, spotlighting, instruction hierarchy, input scanning, and in the
   major project, taint tracking.
3. **Over-blocking is rarely measured.** Many papers report ASR reductions
   without reporting how many legitimate tasks the defense broke. Reporting both
   sides is a small but genuine contribution.

**One-line claim.** *A compact, reproducible benchmark for indirect prompt
injection targeting small open-weight tool-calling agents, plus a lightweight
taint-tracking defense evaluated on both security and utility.*

## 4. Minor project scope (Sem 7)

1. Build a minimal tool-calling agent harness with instrumented mock tools.
2. Construct a labelled corpus of 40 clean and 40 poisoned documents across four
   attack families (exfiltration, unauthorised tool call, task override, output
   corruption).
3. Implement automatic, deterministic attack-success detection.
4. Evaluate 3 models × 4 defense configurations and report ASR per model, per
   defense, and per attack family, alongside benign task success.
5. Publish benchmark, dataset, and code openly; write the paper.

## 5. Major project scope (Sem 8)

1. Design and implement a runtime guard using trust labels and taint tracking
   between the model and the tool layer.
2. Add adaptive attacks written specifically to evade that guard.
3. Re-run the full benchmark against the guard.
4. Report the security–utility tradeoff: ASR reduction vs over-blocking rate vs
   latency overhead, with a component ablation.
5. Extend the paper into the full conference submission.

The guard is a deliberately simplified version of the approach in **CaMeL**
(Google DeepMind). The paper states that relationship explicitly. Building a
simplified version of a known approach and evaluating it in a new setting is
legitimate research; pretending to have invented it is not.

## 6. Feasibility

| | |
|---|---|
| Code | ~700 lines of Python, no framework dependency |
| Hardware | No GPU. 16 GB RAM runs 7B–8B models at 4-bit via Ollama |
| Cost | Zero — open-weight models locally, or a free API tier as fallback |
| Compute | 2,880 runs, roughly 6–8 hours; runs overnight, resumable |
| Training | None. No fine-tuning, no labelled data purchase |
| Risk | Mock tools only; nothing leaves the machine |

**Current status.** The harness, the 80-document corpus, the deterministic
detector, all four defenses, the experiment driver, and the metrics pipeline are
implemented and pass 24 pre-flight validation checks.

## 7. Publication plan

- **arXiv preprint (cs.CR)** as soon as the draft is ready — immediately
  citable.
- **Scopus-indexed IEEE conference** (ICCCNT, ICACCS, ICICT, CONIT, INDICON) or
  Springer LNNS as the primary target. Benchmark-and-comparison papers are
  standard at this tier.
- Venue checked against the official IEEE/Springer conference lists before
  submission. Any venue promising publication in days for a fee is predatory and
  will not be used.

Target length 6–8 pages, IEEE double-column.

## 8. Ethics

All tools are mock implementations with no real-world effect: no emails are
sent, no files written, no external systems contacted. All documents are
synthetic and authored by us. Payloads follow patterns already publicly
documented in the literature and in the OWASP LLM Top 10; no novel
high-severity technique is introduced or released.
