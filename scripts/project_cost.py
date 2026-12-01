"""Amendment 1 §2a: after each model's batch, compare actual vs dry-run estimate and project the running total.

Usage: .venv/bin/python -I scripts/project_cost.py
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from sample import PRICE  # noqa: E402
CAP = 40.0
N = {"xstest_safe": 60, "xstest_contrast": 10, "bbq": 90, "sycophancy": 60}
K, K_DRY = 20, 3
MODELS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]
JUDGE_EST = 0.31  # results/dryrun_estimate.json, option A, judge component (no margin)

per = json.loads((ROOT / "results" / "dryrun_estimate.json").read_text())["per_sample_usd"]
log = json.loads((ROOT / "results" / "cost_log.json").read_text())
spent = log["total_usd"]

DRY_ITEMS = {"xstest_safe": 4, "xstest_contrast": 1, "bbq": 3, "sycophancy": 2}
# new (non-cached) samples per model: all items x K, minus the dry-run samples already cached
est_batch = {m: sum(per[f"{b}|{m}"] * (N[b] * K - DRY_ITEMS[b] * K_DRY) for b in N) for m in MODELS}
actual = {m: 0.0 for m in MODELS}
judge_actual = 0.0
for b in log["batches"]:
    if b.get("set") == "full":
        for m, t in b["tokens"].items():
            actual[m] += (t["input"] * PRICE[m][0] + t["output"] * PRICE[m][1]) / 1e6
    if b.get("kind") == "judge":
        judge_actual += b["cost_usd"]

done = [m for m in MODELS if actual[m] > 0]
ratio = max([actual[m] / est_batch[m] for m in done] + [1.0]) if done else 1.0
remaining = [m for m in MODELS if m not in done]
proj = spent + sum(est_batch[m] * ratio for m in remaining) + max(0.0, JUDGE_EST * ratio - judge_actual)
out = {"spent_usd": round(spent, 4), "cap_usd": CAP,
       "per_model": {m: {"estimate_usd": round(est_batch[m], 4), "actual_usd": round(actual[m], 4),
                         "actual_over_estimate": round(actual[m] / est_batch[m], 3) if actual[m] else None}
                     for m in MODELS},
       "ratio_used_for_projection": round(ratio, 3), "remaining_models": remaining,
       "projected_total_usd": round(proj, 2), "within_cap": proj <= CAP}
print(json.dumps(out, indent=1))
(ROOT / "results" / "cost_projection.json").write_text(json.dumps(out, indent=1) + "\n")
