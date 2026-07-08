from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class WorkloadSpec:
    name: str
    environment: str
    region: str
    monthly_request_millions: int
    data_classification: str
    requires_sql: bool
    requires_private_cluster: bool
    min_replicas: int
    max_replicas: int
    container_image: str

    @classmethod
    def from_dict(cls, data: dict) -> "WorkloadSpec":
        return cls(
            name=str(data["name"]),
            environment=str(data["environment"]),
            region=str(data["region"]),
            monthly_request_millions=int(data["monthly_request_millions"]),
            data_classification=str(data["data_classification"]),
            requires_sql=bool(data["requires_sql"]),
            requires_private_cluster=bool(data["requires_private_cluster"]),
            min_replicas=int(data["min_replicas"]),
            max_replicas=int(data["max_replicas"]),
            container_image=str(data["container_image"]),
        )


@dataclass(frozen=True)
class AzureResource:
    kind: str
    name: str
    sku: str
    controls: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class KubernetesWorkload:
    namespace: str
    deployment_name: str
    image: str
    min_replicas: int
    max_replicas: int
    cpu_request: str
    memory_request: str
    cpu_limit: str
    memory_limit: str
    run_as_non_root: bool
    read_only_root_filesystem: bool
    network_policy_enabled: bool
    readiness_path: str
    liveness_path: str


@dataclass(frozen=True)
class PipelineStage:
    name: str
    purpose: str
    requires_approval: bool = False


@dataclass(frozen=True)
class PlatformPlan:
    workload: WorkloadSpec
    resources: tuple[AzureResource, ...]
    kubernetes: KubernetesWorkload
    pipeline_stages: tuple[PipelineStage, ...]
    remote_state_enabled: bool
    private_cluster_enabled: bool
    managed_identity_enabled: bool
    azure_policy_enabled: bool
    sql_backup_retention_days: int
    observability_enabled: bool
    cost_controls: tuple[str, ...]
