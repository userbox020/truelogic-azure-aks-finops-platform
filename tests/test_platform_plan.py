from truelogic_azure_aks_platform.emitters import AzureDevOpsPipelineEmitter, KubernetesEmitter, TerraformEmitter
from truelogic_azure_aks_platform.models import WorkloadSpec
from truelogic_azure_aks_platform.planner import AzureAksPlatformPlanner
from truelogic_azure_aks_platform.policy import PolicyGuard


def financial_workload() -> WorkloadSpec:
    return WorkloadSpec(
        name="merchant-capital-api",
        environment="production",
        region="eastus2",
        monthly_request_millions=45,
        data_classification="financial",
        requires_sql=True,
        requires_private_cluster=True,
        min_replicas=3,
        max_replicas=12,
        container_image="merchant-capital-api:1.0.0",
    )


def test_planner_builds_financial_azure_controls() -> None:
    plan = AzureAksPlatformPlanner().build(financial_workload())
    kinds = {resource.kind for resource in plan.resources}

    assert "kubernetes_cluster" in kinds
    assert "sql_database" in kinds
    assert "key_vault" in kinds
    assert "log_analytics" in kinds
    assert plan.private_cluster_enabled is True
    assert plan.sql_backup_retention_days >= 30


def test_policy_guard_passes_hardened_platform() -> None:
    plan = AzureAksPlatformPlanner().build(financial_workload())
    report = PolicyGuard().review(plan)

    assert report.passed is True
    assert report.score == 100


def test_emitters_include_iac_pipeline_and_kubernetes_hardening() -> None:
    plan = AzureAksPlatformPlanner().build(financial_workload())
    terraform = TerraformEmitter().render(plan)
    kubernetes = KubernetesEmitter().render(plan)
    pipeline = AzureDevOpsPipelineEmitter().render(plan)

    assert 'backend "azurerm"' in terraform
    assert "azurerm_kubernetes_cluster" in terraform
    assert "azurerm_sql_database" in terraform
    assert "runAsNonRoot: true" in kubernetes
    assert "readOnlyRootFilesystem: true" in kubernetes
    assert "kind: NetworkPolicy" in kubernetes
    assert "terraform_plan" in pipeline
    assert "security_gate" in pipeline
    assert "deploy_production" in pipeline


def test_policy_guard_detects_missing_private_cluster() -> None:
    workload = WorkloadSpec(
        name="merchant-capital-api",
        environment="production",
        region="eastus2",
        monthly_request_millions=45,
        data_classification="financial",
        requires_sql=True,
        requires_private_cluster=False,
        min_replicas=3,
        max_replicas=12,
        container_image="merchant-capital-api:1.0.0",
    )
    plan = AzureAksPlatformPlanner().build(workload)
    report = PolicyGuard().review(plan)

    assert report.passed is False
    assert any(finding.control == "private_aks" and not finding.passed for finding in report.findings)
