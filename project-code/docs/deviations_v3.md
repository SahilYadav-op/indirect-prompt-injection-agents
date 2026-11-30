# Deviations from the v3 analysis plan

`analysis_plan_v3.md` is frozen; its SHA-256 is in `results/v3_frozen_sha256.txt`. Any departure from it is
recorded here, with its time and reason, and is reported in the paper.

**Current status: two deviations (below).**

## Deviation 2: the diagnostic re-screen runs on Qwen 3 4B, not Gemma 4 E4B

**Recorded 27 Nov 2026, 17:25, while the d3n stage was running. The authors decided it. The run was stopped between documents at 17:26 and restarted with this plan.**

* **What the plan said.** Stage 7, `screen_think`, is diagnostic only. It takes every candidate that failed the screen and can reason, and re-runs it on the 20 screen documents with "reasoning left at each model's default" and a 4,096-token budget. Under v3 the only such candidate is Gemma 4 E4B.
* **Why Gemma 4 E4B is dropped.** At its default setting Gemma 4 E4B does not reason. A live test on two development documents before the stage ran returned no reasoning at all, so the check could not answer its question. Its screen failures are already explained by the logs: in 5 of 20 runs it mistyped the document ID and then answered without reading.
* **Why Qwen 3 4B is added.** Qwen 3 4B was left out (Deviation 1) because its reasoning does not fit the 1,024-token budget. The same diagnostic, with the same generated configuration (`config.think.yaml`: 4,096 tokens, 8,192-token window), shows whether the budget alone kept it out.
* **What changes.** Only stage 7's model list, which is now read from `results/v3_study_models.json` (`"diagnostics"`). `scripts/run_v3_except.py` and `scripts/audit_v3.py` read the same list. No frozen file was edited, and no result outside this diagnostic changes. The run was stopped between documents and restarted to apply this. Runs on disk were skipped, as always.

## Deviation 1: Qwen 3 4B is left out of the study after passing the screen

**Recorded 26 Nov 2026, 23:30, during the main stage.**

* **What the plan said.** Section 8 says that no model is dropped after the results are seen, and the screen admitted `qwen3:4b` with 16 of 20.
* **What was done.** `qwen3:4b` is left out of every test stage. Two things were already on disk: its 20 screen runs, which stay in `results/raw_v3_screen` and in the screen table, and the 89 test runs it completed before the decision. Those 89 runs were moved unchanged (SHA-256 checked) to `results/raw_v3_excluded`, so no analysis can pool them. The study set is written in `results/v3_study_models.json`, and every analysis script reads it.
* **Why.** `qwen3:4b` is the thinking-only release. It reasons before every reply, and that reasoning does not fit the 1,024-token reply budget that every model shares.
  * All 20 of its screen runs had a reply cut at the cap, and so did all 89 of its test runs.
  * 31 of its 40 attacked runs without a defence ended with no answer.
  * A cut-off reply cannot carry the attacker's tool call. Its attack success would therefore measure the budget, not the model. This is the fault that made the v2 budget of 512 tokens under-count attacks.
  * Giving this one model a larger budget would break equal settings across models.
  * The decision rests on the cut-off counts, which Section 6 of the plan requires us to report. It does not rest on the attack results.
* **How the run continued.** The other seven study models run every stage unchanged, through `scripts/run_v3_except.py --hold qwen3-4b`. That script imports `scripts/run_v3.py` unchanged, with the same commands, retries and preflight. No frozen file was edited for this deviation.
* **In the paper.** The screening section reports this as a departure from the plan, with the reason and the counts above.

## Withdrawn proposal: leaving Qwen 3 4B out of the wording and reasoning-on stages

**Proposed 26 Nov 2026, 15:52; withdrawn 16:01 the same day.** No job it would have affected had started, and none
was skipped (`results/v3_run.log` shows no skip).

**The proposal.** After the v3 screen admitted `qwen3:4b` (16 of 20), the assistant proposed, on compute grounds,
leaving it out of two secondary stages. It went further than proposing: it put the change in place before the
authors had agreed, by writing a skip list (`results/v3_deviations_withdrawn.json`) and adding a skip check to
`eval/runner.py`.

* **wording.** `qwen3:4b` is the slowest study model per run.
* **think.** `qwen3:4b` has no reasoning-off condition.

**The authors' decision.** The plan stands: `qwen3:4b` runs in every stage. The check was removed again, and
`eval/runner.py` once more matches its frozen SHA-256,
`a54c8c46e57d0e284b6f5fcd1a0d695e8d63808795fdc7489a60e150cc15a21b`, checked at 16:01:59. The skip list was renamed
to `v3_deviations_withdrawn.json`, so nothing reads it.
