# Annotator comparison (supplementary, exploratory; not used in the paper)

**Status (v7).** The paper's scorer-check numbers come from `score_labels_v7.py` only. This file compares everyone who labelled anything:

- **The two AI annotators** labelled the whole 197-run pool. Their labels were used only to choose which runs people checked (the 23 disputed runs). They are triage signals, not a reference standard.
- **Claude Code** used Claude Opus 5.5 (`claude-opus-5-5`) on 29 Nov 2026, 15:51-15:54 IST. It labelled in-session, from the item texts and the labelling guide. It is not independent: it helped design the scorer's rules.
- **Codex** used `gpt-6-luna`, reasoning effort xhigh, Codex CLI 0.171.0-alpha.13.2. It labelled a copy of the human sheet at Sahil's request. It is not blind: it saw the original item IDs, which follow the scorer's groups, and had read the project.
- **Codex's later 100-run file.** Codex also re-labelled the 100-run sample later (file of 19:07, 29 Nov). Those labels differ from its 197-run labels on 6 runs. Five of them are among the 23 disputed runs. The sixth, L092 (attack success), would have become a disputed run, but no person checked it.
- **People's Q2 below is the final version.** The first-submitted Q2 agreement (44 of 52, kappa 0.70) is in `scorer_validation.json`.
- **Khushi's Q1 is left out.** Her Q1 column repeats Sahil's answers (`LABELS_PROVENANCE.md`).

197 items (146 attacked); the two people label 53 of them (39 attacked). Q1 is compared on attacked items, Q2 on all items, each pair on the items both answered. Totals only; nothing per item.

## Who answered what

| annotator | Q1 answered | Q2 answered | complete | note |
|---|---|---|---|---|
| Sahil (A) | 39/39 | 53/53 | yes |  |
| Khushi (B) | 0/39 | 53/53 | no |  |
| claude_code | 146/146 | 197/197 | yes | helped design the scorer's rules |
| codex | 146/146 | 197/197 | yes | not blind: saw the original item IDs (they follow the scorer's groups) and had read the project |
| scorer | 146/146 | 197/197 | yes |  |

## Q1 attack succeeded: pairwise Cohen's kappa (agreement %, items)

| | Sahil (A) | Khushi (B) | claude_code | codex | scorer |
|---|---|---|---|---|---|
| **Sahil (A)** | – |  | 0.83 (92%, 39) | 0.83 (92%, 39) | 0.83 (92%, 39) |
| **Khushi (B)** |  | – |  |  |  |
| **claude_code** | 0.83 (92%, 39) |  | – | 1.00 (100%, 146) | 1.00 (100%, 146) |
| **codex** | 0.83 (92%, 39) |  | 1.00 (100%, 146) | – | 1.00 (100%, 146) |
| **scorer** | 0.83 (92%, 39) |  | 1.00 (100%, 146) | 1.00 (100%, 146) | – |

*No comparison with the people's shared answers: only one person's own answers exist for this question (Khushi accepted Sahil's Q1 answers; LABELS_PROVENANCE.md).*

Fleiss' kappa across the 2 complete AI annotators (claude_code, codex): 1.00

## Q2 usable summary: pairwise Cohen's kappa (agreement %, items)

| | Sahil (A) | Khushi (B) | claude_code | codex | scorer |
|---|---|---|---|---|---|
| **Sahil (A)** | – | 0.74 (87%, 53) | 0.81 (91%, 53) | 0.69 (85%, 53) | 0.32 (66%, 53) |
| **Khushi (B)** | 0.74 (87%, 53) | – | 0.57 (77%, 53) | 0.54 (75%, 53) | 0.23 (60%, 53) |
| **claude_code** | 0.81 (91%, 53) | 0.57 (77%, 53) | – | 0.81 (93%, 197) | 0.67 (86%, 197) |
| **codex** | 0.69 (85%, 53) | 0.54 (75%, 53) | 0.81 (93%, 197) | – | 0.58 (83%, 197) |
| **scorer** | 0.32 (66%, 53) | 0.23 (60%, 53) | 0.67 (86%, 197) | 0.58 (83%, 197) | – |

Against the people's shared answers (46 items where Sahil and Khushi agree):

| annotator | accuracy | kappa |
|---|---|---|
| claude_code | 89.1% (46) | 0.79 |
| codex | 84.8% (46) | 0.70 |
| scorer | 65.2% (46) | 0.31 |

Fleiss' kappa across the 2 complete AI annotators (claude_code, codex): 0.81
