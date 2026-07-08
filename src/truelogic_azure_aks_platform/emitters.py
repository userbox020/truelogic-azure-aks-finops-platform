from __future__ import annotations

import json

from .models import PlatformPlan


class TerraformEmitter:
    def render(self, plan: PlatformPlan) -> str:
        lines = [
            'terraform {',
            '  backend "azurerm" {',
            '    resource_group_name  = "rg-tfstate-prod"',
            '    storage_account_name = "tfstateplatformprod"',
            '    container_name       = "terraform"',
            f'    key                  = "{plan.workload.name}-{plan.workload.environment}.tfstate"',
            '  }',
            '}',
            '',
            'provider "azurerm" {',
            '  features {}',
            '}',
            '',
        ]

        for resource in plan.resources:
            safe_name = resource.name.replace("-", "_")
            controls = json.dumps(list(resource.controls))
            lines.extend(
                [
                    f'# controls: {controls}',
                    f'resource "azurerm_{resource.kind}" "{safe_name}" {{',
                    f'  name     = "{resource.name}"',
                    f'  location = "{plan.workload.region}"',
                    f'  sku_name = "{resource.sku}"',
                    '  tags = {',
                    f'    environment = "{plan.workload.environment}"',
                    f'    workload    = "{plan.workload.name}"',
                    f'    data_class  = "{plan.workload.data_classification}"',
                    '  }',
                    '}',
                    '',
                ]
            )
        return "\n".join(lines)


class KubernetesEmitter:
    def render(self, plan: PlatformPlan) -> str:
        k8s = plan.kubernetes
        return f"""apiVersion: apps/v1
kind: Deployment
metadata:
  name: {k8s.deployment_name}
  namespace: {k8s.namespace}
spec:
  replicas: {k8s.min_replicas}
  selector:
    matchLabels:
      app: {k8s.deployment_name}
  template:
    metadata:
      labels:
        app: {k8s.deployment_name}
    spec:
      securityContext:
        runAsNonRoot: {str(k8s.run_as_non_root).lower()}
      containers:
        - name: api
          image: {k8s.image}
          ports:
            - containerPort: 8080
          readinessProbe:
            httpGet:
              path: {k8s.readiness_path}
              port: 8080
          livenessProbe:
            httpGet:
              path: {k8s.liveness_path}
              port: 8080
          resources:
            requests:
              cpu: {k8s.cpu_request}
              memory: {k8s.memory_request}
            limits:
              cpu: {k8s.cpu_limit}
              memory: {k8s.memory_limit}
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: {str(k8s.read_only_root_filesystem).lower()}
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: {k8s.deployment_name}
  namespace: {k8s.namespace}
spec:
  minReplicas: {k8s.min_replicas}
  maxReplicas: {k8s.max_replicas}
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: {k8s.deployment_name}
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: {k8s.deployment_name}-ingress
  namespace: {k8s.namespace}
spec:
  podSelector:
    matchLabels:
      app: {k8s.deployment_name}
  policyTypes:
    - Ingress
    - Egress
"""


class AzureDevOpsPipelineEmitter:
    def render(self, plan: PlatformPlan) -> str:
        stages = []
        for stage in plan.pipeline_stages:
            approval_note = "\n      - script: echo Waiting for environment approval" if stage.requires_approval else ""
            stages.append(
                f"""- stage: {stage.name}
  displayName: {stage.purpose}
  jobs:
    - job: {stage.name}_job
      steps:
      - script: echo Running {stage.purpose}{approval_note}"""
            )
        return """trigger:
  branches:
    include:
      - main

variables:
  imageName: "{image}"
  environmentName: "{environment}"

stages:
{stages}
""".format(
            image=plan.kubernetes.image,
            environment=plan.workload.environment,
            stages="\n".join(stages),
        )
