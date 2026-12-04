# Annotator comparison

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
