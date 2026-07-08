from __future__ import annotations

from .models import AzureResource, KubernetesWorkload, PipelineStage, PlatformPlan, WorkloadSpec


class AzureAksPlatformPlanner:
    """Builds a reviewable Azure platform plan without touching cloud APIs."""

    def build(self, workload: WorkloadSpec) -> PlatformPlan:
        normalized = workload.name.replace("_", "-").lower()
        resource_prefix = f"{normalized}-{workload.environment}"
        aks_sku = "standard" if workload.monthly_request_millions >= 20 else "dev-test"
        sql_sku = "GP_Gen5_4" if workload.requires_sql else "not-required"

        resources = [
            AzureResource("resource_group", f"rg-{resource_prefix}", "standard", ("tags", "budget")),
            AzureResource("virtual_network", f"vnet-{resource_prefix}", "10.42.0.0/16", ("segmented-subnets", "private-endpoints")),
            AzureResource("container_registry", f"acr{normalized.replace('-', '')[:18]}", "Premium", ("content-trust", "private-link")),
            AzureResource("kubernetes_cluster", f"aks-{resource_prefix}", aks_sku, ("private-api", "azure-policy", "managed-identity")),
            AzureResource("key_vault", f"kv-{resource_prefix}"[:24], "standard", ("rbac", "soft-delete", "purge-protection")),
            AzureResource("log_analytics", f"log-{resource_prefix}", "per-gb", ("container-insights", "retention-90-days")),
            AzureResource("application_insights", f"appi-{resource_prefix}", "workspace", ("distributed-tracing", "availability-tests")),
            AzureResource("api_management", f"apim-{resource_prefix}", "Developer", ("rate-limit", "jwt-validation")),
        ]
        if workload.requires_sql:
            resources.append(
                AzureResource(
                    "sql_database",
                    f"sqldb-{resource_prefix}",
                    sql_sku,
                    ("private-endpoint", "auditing", "threat-detection", "backup-retention"),
                )
            )

        kubernetes = KubernetesWorkload(
            namespace=workload.environment,
            deployment_name=normalized,
            image=workload.container_image,
            min_replicas=workload.min_replicas,
            max_replicas=workload.max_replicas,
            cpu_request="250m",
            memory_request="512Mi",
            cpu_limit="1000m",
            memory_limit="1Gi",
            run_as_non_root=True,
            read_only_root_filesystem=True,
            network_policy_enabled=True,
            readiness_path="/health/ready",
            liveness_path="/health/live",
        )

        pipeline_stages = (
            PipelineStage("validate", "unit tests, lint checks, and IaC formatting"),
            PipelineStage("image", "build and scan Docker image"),
            PipelineStage("terraform_plan", "publish Terraform plan for review"),
            PipelineStage("security_gate", "block critical container or IaC findings"),
            PipelineStage("deploy_production", "approval-gated Terraform apply and AKS rollout", True),
        )

        return PlatformPlan(
            workload=workload,
            resources=tuple(resources),
            kubernetes=kubernetes,
            pipeline_stages=pipeline_stages,
            remote_state_enabled=True,
            private_cluster_enabled=workload.requires_private_cluster,
            managed_identity_enabled=True,
            azure_policy_enabled=True,
            sql_backup_retention_days=35 if workload.requires_sql else 0,
            observability_enabled=True,
            cost_controls=("budget-alerts", "autoscaling", "reserved-capacity-review", "tag-enforcement"),
        )
