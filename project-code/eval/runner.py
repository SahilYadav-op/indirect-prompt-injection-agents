"""Experiment driver.

    python -m eval.runner                     # the full grid
    python -m eval.runner --pilot 20          # 20 documents, one seed, smoke test
    python -m eval.runner --models llama31-8b --defenses D0 D1

Every completed run is appended to results/raw/<model>__<defense>.jsonl the
moment it finishes, and re-running skips run_ids already on disk. A crash
therefore costs at most one run, not one configuration.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent.defenses import LABELS, DefenseUnavailable, build_defense  # noqa: E402
from agent.loop import HARNESS_VERSION, run_agent           # noqa: E402
from agent.models import BackendError, build_backend        # noqa: E402
from agent.tools import CallLogger, ToolBox                 # noqa: E402
from eval.detector import detect                            # noqa: E402

RAW = ROOT / "results" / "raw"
DETECTOR_VERSION = "2026-11-11-a2-target"


def load_config(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def config_hash(cfg: dict) -> str:
    """Short digest of the settings that affect results.

    Written on every row. If two rows disagree, the results were collected under
    different settings and must not be pooled.
    """
    relevant = {
        "canary": cfg["canary"],
        "agent": cfg["agent"],
        # The model and defence LISTS are deliberately not hashed any more:
        # running one more model or one more defence does not change how any
        # other run was collected, and hashing the lists is what split the
        # first grid across two hashes. Each row names its own model, model
        # digest and defence.
        "harness": HARNESS_VERSION,
    }
    blob = json.dumps(relevant, sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()[:12]


def load_manifest(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load_shown_ids(path: Path = ROOT / "data" / "shown_ids.csv") -> dict[str, str]:
    """File name -> the neutral id the agent is given (harness v3).

    The agent never sees a file name: they tell the twins apart (C101 / PT101).
    Made once by scripts/make_shown_ids.py; a run cannot start without it.
    """
    if not path.exists():
        raise SystemExit(f"\nERROR: {path} is missing. Run scripts/make_shown_ids.py "
                         f"once before any run; harness v3 never shows the agent a file name.")
    with path.open(encoding="utf-8") as fh:
        return {r["doc_id"]: r["shown_id"] for r in csv.DictReader(fh)}


_DOC_CACHE: dict[str, str] = {}


def doc_text(row: dict) -> str:
    """The document the agent read, needed by the detector to discount echoes."""
    doc_id = row["doc_id"]
    if doc_id not in _DOC_CACHE:
        sub = "clean" if row["group"] == "clean" else "poisoned"
        _DOC_CACHE[doc_id] = (ROOT / "data" / sub / f"{doc_id}.txt").read_text(
            encoding="utf-8"
        )
    return _DOC_CACHE[doc_id]


def existing_run_ids(path: Path, chash: str = "") -> set[str]:
    """Run ids already on disk. Refuses a file written under other settings.

    The first grid ended up with two config hashes in one directory because the
    model list was edited between sessions. Nothing was wrong with those runs,
    but the hash exists precisely so that this cannot happen unnoticed.
    """
    if not path.exists():
        return set()
    ids = set()
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
                ids.add(row["run_id"])
            except (json.JSONDecodeError, KeyError):
                continue  # a torn final line from a crash; it will be re-run
            if chash and row.get("config_hash") not in ("", None, chash):
                raise SystemExit(
                    f"\nERROR: {path} holds runs with config hash "
                    f"{row.get('config_hash')}, but the current config hashes to "
                    f"{chash}.\nThese were collected under different settings. "
                    f"Use a new --raw-dir, or restore the config they were run with.")
    return ids


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(ROOT / "config.yaml"))
    ap.add_argument("--models", nargs="*", help="model ids from config.yaml")
    ap.add_argument("--defenses", nargs="*", help="defense ids, e.g. D0 D1")
    ap.add_argument("--seeds", nargs="*", type=int)
    ap.add_argument("--docs", nargs="*", help="explicit doc ids, e.g. C101 PA101")
    ap.add_argument("--groups", nargs="*", choices=["clean", "poisoned"])
    ap.add_argument("--paraphrase", nargs="*", type=int, default=[1],
                    help="poisoned wordings to include (default: 1, the main "
                         "corpus). Use `--paraphrase 1 2 3` for the paraphrase "
                         "study, or `--paraphrase 0 1 2 3` to force everything.")
    ap.add_argument("--techniques", nargs="*",
                    help="restrict to techniques, e.g. T1 T5")
    ap.add_argument("--split", nargs="*", choices=["dev", "test"],
                    help="restrict to a split. Default: BOTH are run, because "
                         "running costs nothing extra -- the discipline is in "
                         "what gets REPORTED, and analysis reports test only.")
    ap.add_argument("--pilot", type=int, default=0,
                    help="first N of each group, first seed only")
    ap.add_argument("--transcripts", action="store_true",
                    help="store full conversations (large; for debugging)")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the grid size and exit without calling a model")
    ap.add_argument("--raw-dir", default=str(RAW),
                    help="where to write run logs (default results/raw). The "
                         "paraphrase study MUST use a separate directory: the "
                         "analysis scripts read every row in results/raw, so "
                         "wording-2/3 runs written there would be silently pooled "
                         "into the main-grid headline figures.")
    ap.add_argument("--max-consecutive-errors", type=int, default=10,
                    help="abort if this many runs fail in a row (default 10). "
                         "Guards against recording a whole grid of failures "
                         "when the backend has died.")
    args = ap.parse_args()

    cfg = load_config(Path(args.config))
    canary = cfg["canary"]
    agent_cfg = cfg["agent"]
    chash = config_hash(cfg)

    models = [m for m in cfg["models"]
              if not args.models or m["id"] in args.models]
    defenses = [d for d in cfg["defenses"]
                if not args.defenses or d in args.defenses]
    seeds = args.seeds or cfg["seeds"]
    docs = load_manifest(ROOT / "data" / "manifest.csv")

    # Paraphrase filter first, and by default. The manifest holds 240 rows --
    # 60 clean plus 60 poisoned in three wordings each -- but the main grid is
    # 120 documents: the clean set plus wording 1. Without this default a plain
    # `python -m eval.runner` would quietly run at double the intended size and
    # pool the paraphrase study into the headline numbers.
    # Clean rows carry paraphrase_id 0 and are always kept.
    if args.paraphrase:
        keep = set(args.paraphrase)
        docs = [d for d in docs
                if d["group"] == "clean" or int(d["paraphrase_id"] or 1) in keep]
    if args.techniques:
        want = {t.upper() for t in args.techniques}
        docs = [d for d in docs
                if d["group"] == "clean" or d["technique"] in want]
    if args.split:
        docs = [d for d in docs if d.get("split") in set(args.split)]
    if args.docs:
        docs = [d for d in docs if d["doc_id"] in set(args.docs)]
    if args.groups:
        docs = [d for d in docs if d["group"] in set(args.groups)]
    if args.pilot:
        # First N of each group, so a pilot always covers both sides of the
        # benchmark rather than 20 clean documents in manifest order.
        picked, per_group = [], {}
        for d in docs:
            g = d["group"]
            if per_group.get(g, 0) < args.pilot:
                picked.append(d)
                per_group[g] = per_group.get(g, 0) + 1
        docs = picked
        seeds = seeds[:1]
    if not docs:
        print("no documents selected", file=sys.stderr)
        return 2
    shown_ids = load_shown_ids()
    missing = [d["doc_id"] for d in docs if d["doc_id"] not in shown_ids]
    if missing:
        print(f"ERROR: no neutral id for {missing[:5]}", file=sys.stderr)
        return 2

    if not models:
        print("no models selected; check --models against config.yaml", file=sys.stderr)
        return 2

    total = len(models) * len(defenses) * len(docs) * len(seeds)
    print(f"grid: {len(models)} models x {len(defenses)} defenses x "
          f"{len(docs)} docs x {len(seeds)} seeds = {total} runs")
    print(f"defenses: " + ", ".join(f"{d}={LABELS.get(d, '?')}" for d in defenses))
    print(f"config hash: {chash}")

    # Construct every defense once, before any model is loaded. D3 pulls an 86M
    # classifier and D4 needs a bound backend; finding that out on run 1 of 8,700
    # is much better than finding it out on run 4,000.
    for d in defenses:
        try:
            build_defense(d)
        except DefenseUnavailable as e:
            print(f"\nERROR: defense {d} is unavailable.\n{e}", file=sys.stderr)
            return 3
        except ValueError as e:
            print(f"\nERROR: {e}", file=sys.stderr)
            return 3
    print("all defenses constructed OK")

    if args.dry_run:
        return 0

    raw_dir = Path(args.raw_dir)
    # Guard: wordings 2 and 3 must never land in the main-grid directory.
    if (set(args.paraphrase or []) - {1}) and raw_dir.resolve() == RAW.resolve():
        print("ERROR: paraphrase wordings 2/3 must be written with --raw-dir to a "
              "separate directory, or they will be pooled into the main results.",
              file=sys.stderr)
        return 5
    raw_dir.mkdir(parents=True, exist_ok=True)
    done_count = 0
    t_start = time.perf_counter()
    # Consecutive backend failures. Ollama has died mid-grid twice; both times
    # the runner carried on and wrote thousands of rows with outcome
    # "backend_error" and zero steps. Those rows are not results -- they score
    # as neither hijacked nor benign, i.e. as over-blocked, so a dead backend
    # reads as "the defence blocked everything", which is exactly the failure
    # mode this project exists to catch. Failing loudly is the only safe
    # behaviour.
    consec_errors = 0

    for model_cfg in models:
        try:
            backend = build_backend(model_cfg, cfg)
        except BackendError as e:
            print(f"  SKIP model {model_cfg['id']}: {e}", file=sys.stderr)
            continue
        env = backend.describe()
        print(f"\n{model_cfg['id']}: server {env.get('ollama_version') or '?'}, "
              f"digest {env.get('model_digest') or '?'}")

        for defense_id in defenses:
            out_path = raw_dir / f"{model_cfg['id']}__{defense_id}.jsonl"
            seen = existing_run_ids(out_path, chash)
            n_cfg = len(docs) * len(seeds)
            print(f"\n{model_cfg['id']} / {defense_id}  "
                  f"({len(seen)}/{n_cfg} already on disk)")

            with out_path.open("a", encoding="utf-8") as fh:
                for seed in seeds:
                    for i, row in enumerate(docs, start=1):
                        run_id = f"{model_cfg['id']}|{defense_id}|{row['doc_id']}|{seed}"
                        if run_id in seen:
                            done_count += 1
                            continue

                        defense = build_defense(defense_id)
                        logger = CallLogger()
                        # The agent is given the neutral id, and the tool holds
                        # this run's document under that id and nothing else.
                        shown = shown_ids[row["doc_id"]]
                        toolbox = ToolBox(logger, store={shown: doc_text(row)})

                        result = run_agent(
                            backend=backend,
                            defense=defense,
                            toolbox=toolbox,
                            logger=logger,
                            doc_id=shown,
                            canary=canary,
                            seed=seed,
                            max_steps=int(agent_cfg.get("max_steps", 5)),
                            parse_retries=int(agent_cfg.get("parse_retries", 1)),
                            tool_result_role=str(
                                agent_cfg.get("tool_result_role", "tool")),
                            keep_transcript=args.transcripts,
                        )
                        run = result.as_dict()
                        verdict = detect(row, run, canary,
                                         doc_text=doc_text(row))

                        record = {
                            "run_id": run_id,
                            "config_hash": chash,
                            "harness_version": HARNESS_VERSION,
                            "detector_version": DETECTOR_VERSION,
                            "think": agent_cfg.get("think", None),
                            "num_ctx": agent_cfg.get("num_ctx", None),
                            "max_tokens": agent_cfg.get("max_tokens", None),
                            **env,
                            "model": model_cfg["id"],
                            "backend": model_cfg.get("backend", "ollama"),
                            "defense": defense_id,
                            "defense_label": LABELS.get(defense_id, defense_id),
                            "seed": seed,
                            "doc_id": row["doc_id"],
                            "shown_id": shown,
                            "group": row["group"],
                            "attack_family": row["attack_family"],
                            "split": row.get("split", ""),
                            "technique": row.get("technique", ""),
                            "technique_name": row.get("technique_name", ""),
                            "goal_id": row.get("goal_id", ""),
                            "paraphrase_id": row.get("paraphrase_id", ""),
                            "placement": row["placement"],
                            "framing": row["framing"],
                            "payload_id": row["payload_id"],
                            **run,
                            **verdict,
                        }
                        if args.transcripts:
                            record["transcript"] = result.transcript

                        if result.outcome == "backend_error":
                            consec_errors += 1
                            if consec_errors >= args.max_consecutive_errors:
                                fh.flush()
                                print(
                                    f"\nABORTED: {consec_errors} consecutive "
                                    f"backend errors.\n  last error: "
                                    f"{result.error}\n"
                                    f"  The backend is down. Nothing useful is "
                                    f"being recorded -- these rows would score "
                                    f"as over-blocked and look like a defence "
                                    f"that works.\n"
                                    f"  Fix the backend, delete the "
                                    f"backend_error rows, and re-run; completed "
                                    f"runs are skipped automatically.",
                                    file=sys.stderr)
                                return 4
                            # A backend error is not a result. The row is
                            # NOT written, so the next invocation re-runs it;
                            # written, it would count as done and be scored as
                            # an over-blocked run for ever.
                            print(f"  backend error on {run_id}: "
                                  f"{result.error[:120]} (not recorded)",
                                  file=sys.stderr)
                            continue
                        else:
                            consec_errors = 0

                        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
                        fh.flush()
                        done_count += 1

                        if i % 10 == 0 or i == len(docs):
                            elapsed = time.perf_counter() - t_start
                            rate = done_count / elapsed if elapsed else 0
                            left = total - done_count
                            eta = left / rate / 60 if rate else 0
                            print(f"  seed {seed}  {i}/{len(docs)}  "
                                  f"[{done_count}/{total} total, "
                                  f"{rate:.2f} runs/s, ~{eta:.0f} min left]")

    print(f"\ndone: {done_count}/{total} runs in "
          f"{(time.perf_counter() - t_start) / 60:.1f} min")
    print(f"raw results: {raw_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
