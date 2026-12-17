# What Do Prompt Injection Defenses Cost?

Code, documents and complete run logs for the paper *What Do Prompt Injection Defenses Cost? A Matched-Pair
Benchmark for Small Tool-Calling LLM Agents on a Read-Only Task* (S. Yadav, K. Bhagat and V. Nehra; not yet
published).

> **Licence: all rights reserved.** You may view these files and run them only to inspect or reproduce the
> paper's results. Copying, redistribution, reuse in other work and use for training or evaluating models are
> not permitted without written permission. See [LICENSE](LICENSE).

Seven small open-weight models act as tool-calling agents. They read matched pairs of documents, one clean and one
attacked twin, under six settings: D0 (no defense) to D5, plus the D3n ablation. Every run is logged, and every
number in the paper is computed from these logs by a script.

## What the paper points to

| Item | Where |
|---|---|
| Logs of all three runs | first run (Sep 2026): `project-code/results/raw/`; second run (Nov 2026): `project-code/results/raw_v2*/`; final run: `project-code/results/raw_v3*/` |
| The analysis plan, hashed before the final run | `project-code/docs/analysis_plan_v3.md`, SHA-256 `d05d6ddc9611997ac1a640bda94ab1648ed763c643c28554a5f26d928f05e749`, listed with the code's hashes in `project-code/results/v3_frozen_sha256.txt` |
| The departures from the plan | `project-code/docs/deviations_v3.md` |
| Qwen 3 4B, screened and then left out | 20 screen runs in `raw_v3_screen/qwen3-4b__D0.jsonl`; 20 diagnostic runs with a 4,096-token budget in `raw_v3_screen_think/`; its 89 test runs in `raw_v3_excluded/` (40 attacked and 49 clean: all 80 with no defense and 9 clean runs under D1, the runs it had finished when it was left out; kept apart, not among the 7,840) |
| The human check of the scorer (paper, Section VI-F) | `papers/paper_v10/scorer_check/relabel_v9/`: the two labellers' workbooks for all 100 sampled runs, stored as received (`received/`, read-only) with each file's SHA-256 (`received/receipts.json`), the cleaned copy used for scoring and its log (`received/cleaned/`), the key (`relabel_key.json`) and the rules sent to the labellers (`to_send/`); the 11 task-completion runs on which they differed, decided by the two of them together after discussion: `papers/paper_v10/scorer_check/adjudication_v10/` (the sheet as filled, read-only, with its SHA-256 in `received/receipts.json`, and the key `adjudication_key.json`); the scoring script `scorer_check/score_labels_v10.py` and its results (`scorer_validation.json`, `disagreements_v10.csv`; the earlier v9 scoring, with S. Yadav's label on the 11 runs, is kept as `score_labels_v9.py` and `scorer_validation_v9.json`) |
| An earlier, partial check (superseded) | `papers/paper_v10/scorer_check/`: the 53-run sheets, the reconstructed first labels (`as_submitted/`), `LABELS_PROVENANCE.md` and `score_labels_v8.py` (results in `scorer_validation_v8.json`) |

Two of the authors (S. Yadav and K. Bhagat) labelled all 100 sampled runs alone and blind to model and setting, at the
reviewer's request: they agreed on attack success in all 74 attacked runs (Cohen's κ 1.00) and on task completion in
89 of 100 (κ 0.76). They then decided the 11 runs they had differed on together, after discussion. Against these
labels the scoring rules were right on all 74 attacked runs for attack success and on 80 of 100 for task completion.

## Layout

| Path | What it holds |
|---|---|
| `project-code/agent/` | the agent loop, the tools, the model client and the defenses |
| `project-code/eval/` | the runner and the rule-based scorer (`detector.py`) |
| `project-code/data/` | the documents (clean and attacked twins), `manifest.csv`, `payloads.yaml` |
| `project-code/scripts/run_v3.py` | runs the final evaluation, stage by stage |
| `project-code/_backup_harness_*/` | the harness code of the earlier runs |
| `papers/paper_v10/` | every number (`paper_stats.py` writes `numbers.json`), the figures and the paper's build code |
| `annotation_kit/` | the blind kit given to the two AI annotators, and their answers |

The final run's folders:

| Folder | Stage |
|---|---|
| `raw_v3_screen` | capability screen: every candidate, no defense, the 20 clean development documents |
| `raw_v3` | main grid: study models x D0-D5 x the 80 test documents, plus D3n |
| `raw_v3_wording` | wordings 2 and 3 of every test attack, D0-D5, study models of 8B or fewer |
| `raw_v3_think` | reasoning left on (sensitivity run), study models of 8B or fewer that can reason |
| `raw_v3_repeat` | D0 run a second time (repeat-run check) |
| `raw_v3_screen_think` | Qwen 3 4B screened again with a 4,096-token budget (diagnostic only) |
| `raw_v3_excluded` | test runs of the model left out of the study, unchanged and not analysed |

`project-code/README.md` still describes the second run (`run_v2.py`, `raw_v2*`). The final run uses
`scripts/run_v3.py` and the `raw_v3*` folders.

## Rebuilding every number, table and figure

No GPU and no model are needed: everything is computed from the logs and the label workbooks in this repository.
Use Python 3.11 with the packages in `project-code/requirements.txt` (torch, transformers and sentencepiece are needed
only to re-run D3) plus `numpy statsmodels openpyxl python-docx pymupdf`. Run from `papers/paper_v10/`:

```bash
cd papers/paper_v10
python scorer_check/score_labels_v10.py  # Section VI-F: the human check of the scorer -> scorer_check/scorer_validation.json
python paper_stats.py                    # every other number, from the logs -> numbers.json (it also reads the file above)
python figures.py                        # Figs. 1-4 -> figs/*.png and figs/*.pdf
python build_paper.py                    # the paper with Tables I-V -> build/*.docx, and build/*.pdf with Microsoft Word
python verify_paper.py                   # checks the built PDF: every decimal traced to the data, page limit, run counts
```

`build_paper.py` needs two settings: `PAPER_REPO_URL` (this repository's address) and `PAPER_REPO_TAG` (the release,
for example `v1.1`). The PDF is exported by Microsoft Word through `pywin32`, so that step needs Windows; the Word file
is written first, so it is built on any system. The authors' e-mails are not in this repository, so a rebuilt paper has no e-mail line.
No number is typed into the text: each is read from `numbers.json` or `scorer_validation.json`, and each claim that
depends on the data is checked by the build, which stops if the data no longer supports it.

| In the paper | Made by | From |
|---|---|---|
| Table I, related benchmarks | `sec_front.py` (`table_one`) | the cited papers (no data) |
| Table II, attack goals and when an attack counts as successful | `sec_front.py` (`threat`) | the scorer's rules, `project-code/eval/detector.py` |
| Table III, the candidate models and the screen | `sec_front.py` (`models_table`) | `numbers.json`, from `raw_v3_screen/` |
| Table IV, each setting: attack success, genuine task, defended, time | `sec_results.py` (`res_cost`) | `numbers.json`, from `raw_v3/` |
| Table V, the planned comparisons | `sec_results.py` (`planned_table`) | `numbers.json`, from `raw_v3/` |
| Fig. 1, one test run | `figures.py` (`fig_pipeline`) | a diagram (no data) |
| Fig. 2, outcome of every attacked run by setting | `figures.py` (`fig_outcomes`) | `numbers.json` |
| Fig. 3, every model and setting | `figures.py` (`fig_models`) | `numbers.json` |
| Fig. 4, technique by setting | `figures.py` (`fig_tech`) | `numbers.json` |
| Section VI-F, the human check | `scorer_check/score_labels_v10.py` | the workbooks in `scorer_check/relabel_v9/received/` and the joint sheet in `scorer_check/adjudication_v10/received/` |
| Section V-D, the corrections to the earlier runs | `paper_stats.py` | `raw/`, `raw_v2*/` |

Re-running the experiments themselves needs [Ollama](https://ollama.com) 0.30.8 and a GPU; see
`project-code/scripts/run_v3.py`.

## Release

The paper cites release `v1.1` of this repository, so that it points to a fixed version. `v1.0` (16 Dec 2026) is the
same work before the two labellers decided their 11 disputed runs together (fourth review, point B1).

## Not included

- The Python environment (`.venv`).
- The PromptGuard 2 weights, which are gated on Hugging Face. Request access there and download them yourself;
  they are needed only for D3 and D3n.
- A copy of the first run's logs saved before they were re-scored.
