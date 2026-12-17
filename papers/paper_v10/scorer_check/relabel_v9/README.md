# Relabel of the 100 sampled runs (third review, point 1)

Made 5 Dec 2026 by `make_relabel_sheets.py`. Both authors label the same 100 runs (subset_100.json: 74 attacked,
26 clean, every setting, including 3 clean runs each under D2 and D3), both questions, alone and blind to model,
setting and every earlier label.

| File | What it is | Share? |
|---|---|---|
| `to_send/relabel_100_Sahil.xlsx`, `to_send/relabel_100_Khushi.xlsx` | blank sheets, new IDs R001 to R100, different row order each | send |
| `to_send/HOW_TO_LABEL.md`, `to_send/How to label (relabel 100).docx` | the rules (Q1 and Q2 unchanged from November) | send |
| `to_send/How to label - beginner's guide.pdf` | 4-page teaching guide to the same rules, invented examples only (`make_beginner_pdf.py`) | send |
| `SHA256SUMS_sent.txt` | hashes of the two blank sheets as sent | keep |
| `relabel_key.json` | new ID to run; which runs each person labelled before | **private until both sheets are back** |
| `intake_relabel.py` | files a returned sheet byte for byte, read-only, with its SHA-256, then checks it | run on receipt |

Labelled before: 53 runs by both (November), 3 more by Sahil only (the 100-run sheet he started on 30 Nov 2026 and
left; it is kept unchanged in `../_unused_100_sheets_2026-11-29/`). Never labelled by either: 44. Agreement is
therefore reported for all 100 and separately for the 44 unseen runs.

On receipt:

```
python intake_relabel.py "<path to the returned file>" --who Khushi
python intake_relabel.py "<path to the returned file>" --who Sahil
```

Then score both (kappa for Q1 and Q2; scorer errors by setting, D0 against D4, and on the D2 and D3 clean runs),
publish the received sheets and receipts in the repository, and update the paper.

## Received (16 Dec 2026)

| File | What it is |
|---|---|
| `received/relabel_100_Sahil__received_20261216-124831.xlsx` | Sahil's sheet as returned (he filled the sent copy in place, so `to_send/relabel_100_Sahil.xlsx` is now this same file, SHA-256 34f65a1e…; the blank as sent, e5e1a071…, is no longer on disk) |
| `received/relabel_100_Khushi__received_20261216-125059.xlsx` | Khushi's final sheet as returned (see `received/NOTES.md`) |
| `received/relabel_100_Khushi__received_20261216-124834.xlsx` | an earlier file of hers, kept only so the record is complete |
| `received/cleaned/` | the copy of her final sheet used for scoring and `cleaning_log.json` (Q1 emptied on the 26 clean runs; one overwritten ID put back; no label changed), made by `clean_relabel.py` |
| `received/receipts.json` | one receipt per filed file: hash, times, check result |

Scoring: `../score_labels_v9.py` (results now kept in `../scorer_validation_v9.json`; `../disagreements_v9.csv`). Where the two
differ (task completion only), S. Yadav's label is the reference (the authors' choice); the scorer is also compared
with each labeller alone.

Since 17 Dec 2026 (fourth review, point B1) the 11 task-completion disagreements are settled by the two labellers'
joint decision after discussion (`../adjudication_v10/`), and `../score_labels_v10.py` writes the results the paper
uses (`../scorer_validation.json`, version v10). The two sheets in `received/` are unchanged.
