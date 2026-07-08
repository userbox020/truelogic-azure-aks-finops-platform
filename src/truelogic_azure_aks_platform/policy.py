from __future__ import annotations

from dataclasses import dataclass

from .models import PlatformPlan


@dataclass(frozen=True)
class PolicyFinding:
    control: str
    passed: bool
    message: str


@dataclass(frozen=True)
class PlatformReviewReport:
    findings: tuple[PolicyFinding, ...]

    @property
    def passed(self) -> bool:
        return all(finding.passed for finding in self.findings)

    @property
    def score(self) -> int:
        if not self.findings:
            return 0
        passed = sum(1 for finding in self.findings if finding.passed)
        return round((passed / len(self.findings)) * 100)

    def as_dict(self) -> dict:
        return {
            "passed": self.passed,
            "score": self.score,
            "findings": [finding.__dict__ for finding in self.findings],
        }


class PolicyGuard:
    def review(self, plan: PlatformPlan) -> PlatformReviewReport:
        findings = [
            self._check("remote_state", plan.remote_state_enabled, "Terraform remote state is required for team-safe IaC."),
            self._check("private_aks", plan.private_cluster_enabled, "Financial workloads should use a private AKS control plane."),
            self._check("managed_identity", plan.managed_identity_enabled, "Managed identity avoids long-lived service principal secrets."),
            self._check("azure_policy", plan.azure_policy_enabled, "Azure Policy should enforce cluster and resource governance."),
            self._check("observability", plan.observability_enabled, "Log Analytics and Application Insights are required."),
            self._check("non_root", plan.kubernetes.run_as_non_root, "Pods must run as non-root."),
            self._check("read_only_root_fs", plan.kubernetes.read_only_root_filesystem, "Containers should use a read-only root filesystem."),
            self._check("network_policy", plan.kubernetes.network_policy_enabled, "Kubernetes network policies are required."),
            self._check("replica_floor", plan.kubernetes.min_replicas >= 2, "Production services need at least two replicas."),
            self._check("sql_backup", not plan.workload.requires_sql or plan.sql_backup_retention_days >= 30, "SQL backup retention must be at least 30 days."),
            self._check("approval_gate", any(stage.requires_approval for stage in plan.pipeline_stages), "Production deploys need an approval gate."),
            self._check("cost_controls", len(plan.cost_controls) >= 3, "Budget, scaling, and tagging controls should be present."),
        ]
        return PlatformReviewReport(tuple(findings))

    @staticmethod
    def _check(control: str, passed: bool, message: str) -> PolicyFinding:
        return PolicyFinding(control=control, passed=passed, message=message)
