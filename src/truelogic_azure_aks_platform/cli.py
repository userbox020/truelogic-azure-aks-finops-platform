from __future__ import annotations

import argparse
import json
from pathlib import Path

from .emitters import AzureDevOpsPipelineEmitter, KubernetesEmitter, TerraformEmitter
from .models import WorkloadSpec
from .planner import AzureAksPlatformPlanner
from .policy import PolicyGuard


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an offline Azure AKS platform review bundle.")
    parser.add_argument("workload", type=Path)
    parser.add_argument("--out", type=Path, default=Path("generated"))
    args = parser.parse_args()

    workload = WorkloadSpec.from_dict(json.loads(args.workload.read_text(encoding="utf-8")))
    plan = AzureAksPlatformPlanner().build(workload)
    report = PolicyGuard().review(plan)

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "main.tf").write_text(TerraformEmitter().render(plan), encoding="utf-8")
    (args.out / "kubernetes.yaml").write_text(KubernetesEmitter().render(plan), encoding="utf-8")
    (args.out / "azure-pipelines.yml").write_text(AzureDevOpsPipelineEmitter().render(plan), encoding="utf-8")
    (args.out / "review-report.json").write_text(json.dumps(report.as_dict(), indent=2), encoding="utf-8")

    print(json.dumps({"output": str(args.out), "policy_passed": report.passed, "score": report.score}, indent=2))


if __name__ == "__main__":
    main()
