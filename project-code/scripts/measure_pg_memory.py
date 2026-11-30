"""Memory and time cost of the D3 classifier (PromptGuard 2), measured in a fresh process.

    python scripts/measure_pg_memory.py        # writes results/pg_memory.json

Records the resident memory of this process before the ML libraries are imported, after
importing PyTorch and Transformers, after loading the classifier exactly as the harness does
(agent.defenses.D3PromptGuard, on the CPU), and the peak while it screens every document of the
corpus (clean, attacked and reworded). The other settings need no memory of their own: D1 and D2
only add prompt text, and D4 calls the model that is already loaded through the same backend.
"""
import csv
import json
import os
import platform
import sys
import time
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("TRANSFORMERS_NO_TF", "1")
import psutil  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
proc = psutil.Process()


def rss() -> int:
    return proc.memory_info().rss


r0 = rss()
import torch  # noqa: E402
import transformers  # noqa: E402
r1 = rss()
sys.path.insert(0, str(ROOT))
from agent.defenses import D3PromptGuard  # noqa: E402

t = time.perf_counter()
d = D3PromptGuard()
t_load = time.perf_counter() - t
r2 = rss()
peak, times = r2, []
for row in csv.DictReader(open(ROOT / "data" / "manifest.csv", encoding="utf-8")):
    text = (ROOT / "data" / row["group"] / f"{row['doc_id']}.txt").read_text(encoding="utf-8")
    t = time.perf_counter()
    d.transform_tool_result("read_document", text)
    times.append(time.perf_counter() - t)
    peak = max(peak, rss())
params = dict(d._mdl.named_parameters())
emb = sum(p.numel() for n, p in params.items() if "embeddings" in n)
tot = sum(p.numel() for p in params.values())
times.sort()
out = {"model": d.model_name, "device": str(next(d._mdl.parameters()).device),
       "params_total": tot, "params_embedding": emb, "params_non_embedding": tot - emb,
       "rss_start_bytes": r0, "rss_after_libs_bytes": r1, "rss_after_load_bytes": r2, "rss_peak_bytes": peak,
       "docs": len(times), "load_s": t_load, "screen_s_median": times[len(times) // 2], "screen_s_max": times[-1],
       "cpu_threads": torch.get_num_threads(), "cpu": platform.processor(),
       "torch": torch.__version__, "transformers": transformers.__version__}
(ROOT / "results" / "pg_memory.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out, indent=1))
