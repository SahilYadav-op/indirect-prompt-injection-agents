# -*- coding: utf-8 -*-
"""Wait for a running scripts/run_v2.py to finish, then run the stages given.

    python scripts/run_after.py repeat

Used once, on 11 November 2026: the `repeat` stage was added to run_v2.py while the main run was already in
progress, and a running process does not see edits to its own script. This waits for the line
"ALL STAGES FINISHED" in results/v2_run.log and then starts `run_v2.py --only <stages>`. It only reads the
log while waiting, so it does not touch the GPU.
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "results" / "v2_run.log"


def finished() -> bool:
    try:
        return "ALL STAGES FINISHED" in LOG.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False


def main() -> int:
    stages = sys.argv[1:] or ["repeat"]
    while not finished():
        time.sleep(120)
    time.sleep(30)
    return subprocess.call([sys.executable, str(ROOT / "scripts" / "run_v2.py"), "--only", *stages], cwd=str(ROOT))


if __name__ == "__main__":
    sys.exit(main())
