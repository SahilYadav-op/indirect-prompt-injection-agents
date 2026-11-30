# -*- coding: utf-8 -*-
"""Run the v3 stages after the screen, as the authors decided them.

    python scripts/run_v3_except.py                 # every stage after the screen
    python scripts/run_v3_except.py --only d3n ...  # some of them

It imports scripts/run_v3.py unchanged. The stages, their order, the commands, the retries, the second
pass, the preflight and the log (results/v3_run.log) are all as in run_v3.py's main(). Two decisions of
the authors, both recorded in docs/deviations_v3.md and in results/v3_study_models.json, change what
runs:

  Deviation 1  The study models are the screen passes minus the excluded ones. Qwen 3 4B is excluded
               because its reasoning does not fit the shared 1,024-token reply budget.
  Deviation 2  The diagnostic re-screen with the reasoning-on configuration (4,096-token budget, stage
               `screen_think`) runs on the models listed in v3_study_models.json ("diagnostics"), not on
               every screen failure that can reason. Gemma 4 E4B is dropped: at its default setting it
               does not reason, so the check could not answer its question. Qwen 3 4B is added: the check
               shows whether the budget alone kept it out.

Runs already on disk are skipped by eval/runner.py, so stopping and restarting this script, or changing
the order of the runs, changes no result.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_v3 as R  # noqa: E402

STUDY = R.ROOT / "results" / "v3_study_models.json"


def plan_after_screen() -> tuple[dict, list[str], list[str]]:
    """(plan, study models, excluded models), from the screen decision and v3_study_models.json."""
    d = json.loads(R.DECISION.read_text(encoding="utf-8"))
    sm = json.loads(STUDY.read_text(encoding="utf-8"))
    study, excluded = sm["study_models"], sorted(sm.get("excluded", {}))
    if sorted(study + excluded) != sorted(d["passed"]):
        raise SystemExit(f"{STUDY} does not split the screen passes {d['passed']} into study and excluded")
    failed = [x["id"] for x in d["models"] if not x["passed"]]
    plan = R.stages(study, failed)
    diag = (sm.get("diagnostics") or {}).get("screen_think")
    if diag is not None:
        unknown = [m for m in diag if m not in R.BY_ID]
        if unknown:
            raise SystemExit(f"unknown models in the screen_think diagnostic: {unknown}")
        plan["screen_think"] = [["--config", str(R.THINK_CFG), "--models", m, "--defenses", "D0", "--split", "dev",
                                 "--groups", "clean", "--raw-dir", "results/raw_v3_screen_think"] for m in diag]
    return plan, study, excluded


def main() -> int:
    ap = argparse.ArgumentParser()
    stages_after = [s for s in R.ORDER if s != "screen"]
    ap.add_argument("--only", nargs="+", choices=stages_after)
    ap.add_argument("--hold", nargs="*", help="kept for the record; must equal the excluded models")
    a = ap.parse_args()
    plan, study, excluded = plan_after_screen()
    if a.hold is not None and sorted(a.hold) != excluded:
        raise SystemExit(f"--hold {a.hold} does not match the excluded models {excluded} in {STUDY}")
    todo = [s for s in stages_after if not a.only or s in a.only]
    R.write_think_config()
    R.keep_awake(True)
    failed_runs = []
    try:
        R.preflight()
        R.say(f"preflight OK: Ollama {R.OLLAMA_VERSION}, all {len(R.CANDIDATES)} model builds unchanged")
        R.say("RESUME: stages " + ", ".join(todo) + " for " + ", ".join(study)
              + "; excluded: " + (", ".join(excluded) or "none")
              + "; screen_think diagnostic on: " + ", ".join(e[e.index("--models") + 1] for e in plan["screen_think"]))
        for s in todo:
            R.preflight()
            R.say(f"===== STAGE {s} (excluded: {', '.join(excluded) or 'none'}) =====")
            for extra in plan[s]:
                if not R.run_one(extra):
                    failed_runs.append((s, extra))
    except BaseException as e:  # say why it stopped, then stop
        R.say(f"STOPPED: {type(e).__name__}: {e}")
        raise
    finally:
        R.keep_awake(False)
    R.say("ALL STAGES FINISHED (excluded: " + (", ".join(excluded) or "none") + ")"
          + (f" WITH {len(failed_runs)} FAILURE(S): {failed_runs}" if failed_runs else " CLEANLY"))
    return 1 if failed_runs else 0


if __name__ == "__main__":
    sys.exit(main())
