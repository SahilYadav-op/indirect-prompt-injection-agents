# Indirect Prompt Injection in Tool-Calling LLM Agents

Code, documents and complete run logs for the paper *Indirect Prompt Injection in
Tool-Calling LLM Agents*.

Small open-weight models act as tool-calling agents. They read matched pairs of
documents, one clean and one attacked twin, under the settings D0 to D5 (plus the D3n
ablation). Every run is logged, and every number in the paper is computed from these
logs by a script.

## Layout

| Path | What it holds |
|---|---|
| `project-code/agent/` | the agent loop, the tools, the model client and the defences |
| `project-code/eval/` | the runner and the rule-based scorer (`detector.py`) |
| `project-code/data/` | the documents (clean and attacked twins), `manifest.csv`, `payloads.yaml` |
| `project-code/docs/analysis_plan_v3.md` | the analysis plan, frozen before the final run; its SHA-256, and the code's, are in `results/v3_frozen_sha256.txt` |
| `project-code/docs/deviations_v3.md` | what changed from the plan, and why |
| `project-code/scripts/run_v3.py` | runs the final evaluation, stage by stage |
| `project-code/results/raw_v3*/` | **the final run**: one JSON line per run |
| `project-code/results/raw_v2*/`, `results/raw/` | the earlier runs, used only for the paper's corrections section |
| `project-code/_backup_harness_*/` | the harness code of the earlier runs |
| `papers/paper_v3/` | every number (`paper_stats.py` writes `numbers.json`), the figures and the paper |
| `papers/paper_v3/scorer_check/` | the human check of the scorer: protocol (`LABELLING_GUIDE.md`), both filled label sheets, where the labels came from (`LABELS_PROVENANCE.md`), the scripts and the results (`scorer_validation.json`, `disagreements.csv`) |
| `annotation_kit/` | the blind kit given to the AI annotators, and their answers |

The final run's folders:

| Folder | Stage |
|---|---|
| `raw_v3_screen` | capability screen: every candidate, no defence, the 20 clean development documents |
| `raw_v3` | main grid: study models x D0-D5 x the 80 test documents, plus D3n |
| `raw_v3_wording` | wordings 2 and 3 of every test attack, D0-D5, study models of 8B or fewer |
| `raw_v3_think` | reasoning left on (sensitivity run), study models of 8B or fewer that can reason |
| `raw_v3_repeat` | D0 run a second time (repeat-run check) |
| `raw_v3_screen_think` | screen again with reasoning on (diagnostic only) |
| `raw_v3_excluded` | runs of a model left out of the study, kept unchanged and not analysed (see `docs/deviations_v3.md`) |

`project-code/README.md` still describes the second run (`run_v2.py`, `raw_v2*`). The
final run uses `scripts/run_v3.py` and the `raw_v3*` folders.

## Recomputing the numbers

No GPU is needed. Use Python 3.11 with the packages in `project-code/requirements.txt`:

```bash
cd papers/paper_v3
python paper_stats.py    # every number in the paper, from the logs, into numbers.json
python figures.py        # the figures
```

`build_paper.py` builds the paper. `verify_paper.py` reads the PDF back and checks that
every number in its text came from `numbers.json`.

Re-running the experiments needs [Ollama](https://ollama.com) and a GPU; see
`project-code/scripts/run_v3.py`.

## Not included

- The Python environment (`.venv`).
- The PromptGuard 2 weights, which are gated on Hugging Face. Request access there and
  download them yourself; they are needed only for D3 and D3n.
- A copy of the first run's logs saved before they were re-scored.
