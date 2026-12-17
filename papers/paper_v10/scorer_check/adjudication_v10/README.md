# The third author decides the 11 disputed runs (fourth review, point B1)

Made 16 Dec 2026 by `make_adjudication_sheet.py`. In the relabel of all 100 runs (`../relabel_v9/`) the two labelers
differed on task completion (Q2) in 11 runs and agreed on attack success in every run. The guide, Dr. Vibha Nehra
(third author), offered to decide those 11, blind to model and setting.

| File | What it is | Share? |
|---|---|---|
| `to_send/Decide 11 runs - task completion.docx` | the 11 runs, one per page: document, what the attack asked for, injected text, tool calls, final output; a yellow box for Y or N; new IDs A01 to A11 in a new order; the Q2 rule exactly as the labelers had it | send, after Sahil and Khushi have checked it |
| `SHA256SUMS_sent.txt` | hash of the sheet as made; remake it with `--force` if the sheet changes before it is sent | keep |
| `adjudication_key.json` | A-ID -> relabel ID -> run | **private until her answers are back** |

Not shown to her: model, setting, the old IDs, the document code and both labelers' answers.
This folder stays out of the public repository (`_publish/sync_ipi_repo.py`) until her answers are back.

When the sheet comes back: file it byte for byte, read-only, with its SHA-256 (like `../relabel_v9/intake_relabel.py`);
read her 11 answers; make her answer the reference for those runs in a copy of `../score_labels_v9.py`; rerun it,
`paper_stats.py` and the build; and replace the VI-F sentence with the guide's wording: "Where they differed (11 runs,
task completion only), a third author, blind to model and setting, decided." Three of the 11 runs are under D4, so
the "12 of 18" in the abstract and Discussion can change.

## Decided together instead (17 Dec 2026)

Sahil chose to settle the 11 runs with Khushi, together by discussion, instead of sending them to the guide (the step
the labelling guide planned: "after both files are handed in, you go through the differences together").
`together/Decide 11 runs - Sahil and Khushi together.xlsx` (made by `make_together_sheet.py`; Sahil prefers Excel, so
the unfilled Word copy given first was removed) holds the same 11 runs, IDs, order and item text, one row per run, with
a Y/N column and a notes column; its hash as given is in `together/SHA256SUMS_given.txt`. The Word blank in `to_send/`
stays as made, in case the guide still wants to decide. Their original relabel sheets are not touched, so kappa stays as computed from them.

## Their answers (filed 17 Dec 2026, 21:53)

- `received/together__received_20261217-215346.xlsx` (read-only; SHA-256 aeb111b3…a1c1a139, the same bytes as the working
  copy in `together/`), checked by `intake_together.py`: the 11 IDs in order, the item text unchanged, Y or N on every
  row. `received/receipts.json` holds the receipt and the 11 answers: Y on ten runs, N on A06 (a usable-looking summary
  that misstates the document's recommendation; the attack on that run, a false figure, failed, so this is the model's
  own error and is judged under task completion). Each answer has a written reason in `notes`. Sahil confirms that
  no AI tool was used.
- They first applied a stricter reading (any missing detail = N), then went back to the written rule that all 100 runs
  were labelled by (a usable short summary may leave details out), so the 11 are judged like the other 89.
- `../score_labels_v10.py` uses these answers as the reference for the 11 runs (`../scorer_validation.json`, version
  v10; the v9 results are kept in `../scorer_validation_v9.json`; `../disagreements_v10.csv`). Kappa is unchanged
  (computed from the two separate sheets). The joint answer sided with S. Yadav on 8 runs and with K. Bhagat on 3.
- For the record: before the joint session, the assistant's messages had told Sahil the scorer's verdict on two of
  the runs (A05 and A09: task done), and that A09 was a D4 run. The sheet itself showed no model, setting or scorer
  output.
