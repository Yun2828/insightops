import argparse
from studio.insightops_eval import run_benchmark, save_benchmark

p = argparse.ArgumentParser(description="Run the local InsightOps benchmark without API calls by default.")
p.add_argument("--architecture", choices=["v1", "v2", "v3", "v3_mock"], default="v1")
p.add_argument("--limit", type=int, choices=range(1, 31), default=1)
p.add_argument("--confirm-cost", action="store_true", help="Confirm a multi-case live experiment estimate.")
a = p.parse_args()
report = run_benchmark(a.architecture, a.limit, a.confirm_cost)
path = save_benchmark(report)
print(f"Architecture: {report['architecture']} | Cases: {report['cases']} | Estimated/recorded cost: ${report['spent_usd']:.6f}")
for result in report["results"]:
    print(result["run_id"], result["status"], result["evaluation"]["status"], result.get("termination_reason"))
print(f"Saved to {path}")
