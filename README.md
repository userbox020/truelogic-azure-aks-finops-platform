# Truelogic Azure AKS FinOps Platform

Compact reference implementation for Truelogic's Senior DevOps Engineer - Financial Company role. It demonstrates how I would structure a secure Azure delivery platform for a financial services workload using AKS, Terraform-style infrastructure planning, Azure DevOps pipeline gates, Kubernetes hardening, SQL deployment concerns, and observability controls.

The project is deterministic and offline. It does not create cloud resources or require Azure credentials, but the generated artifacts are shaped like production platform work: reviewable plans, policy gates, manifests, and pipeline steps.

## Why This Exists

The Truelogic role calls for Azure, Terraform, AKS, Docker, Azure DevOps, Linux, SQL Server, monitoring, and security practices in a financial environment. This repo shows those concerns as executable engineering boundaries rather than a static resume claim.

## What It Shows

- Azure platform plan for resource groups, virtual networks, AKS, ACR, Key Vault, SQL, Log Analytics, Application Insights, and API Management.
- Terraform-style HCL output for reviewable infrastructure changes.
- Kubernetes manifests with probes, resource limits, security context, HPA, service, and network policy.
- Azure DevOps pipeline YAML with test, image, Terraform plan, security scan, and approval-gated apply stages.
- Policy checks for financial-grade controls: private AKS, managed identity, Azure Policy, Key Vault, remote state, SQL backup retention, network policy, and observability.
- Offline pytest suite validating the planner, manifests, and guardrails.

## Architecture

```text
WorkloadSpec
  -> AzureAksPlatformPlanner
  -> PlatformPlan
  -> TerraformEmitter
  -> KubernetesEmitter
  -> AzureDevOpsPipelineEmitter
  -> PolicyGuard
  -> PlatformReviewReport
```

## Quick Start

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m truelogic_azure_aks_platform.cli examples\financial_workload.json --out generated
```

Generated files:

- `generated/main.tf`
- `generated/kubernetes.yaml`
- `generated/azure-pipelines.yml`
- `generated/review-report.json`

## Example Workload

```json
{
  "name": "merchant-capital-api",
  "environment": "production",
  "region": "eastus2",
  "monthly_request_millions": 45,
  "data_classification": "financial",
  "requires_sql": true,
  "requires_private_cluster": true,
  "min_replicas": 3,
  "max_replicas": 12,
  "container_image": "merchant-capital-api:1.0.0"
}
```

## Fit For Truelogic

This project is designed around the posted financial-company DevOps responsibilities: Azure infrastructure, Terraform/IaC, AKS, Azure DevOps pipelines, Docker/Kubernetes operations, SQL Server support, Linux runtime hardening, monitoring, reliability, and cloud/container security.
