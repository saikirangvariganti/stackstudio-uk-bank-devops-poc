# STACKSTUDIO UK Bank DevOps POC

## Overview

This proof-of-concept demonstrates DevOps engineering capabilities for a UK banking data platform, aligned with the **DevOps Engineer** role at STACKSTUDIO DIGITAL LTD. It covers AWS infrastructure-as-code (CloudFormation + Terraform), Apache Airflow (MWAA) pipeline management, Jenkins and GitHub Actions CI/CD pipelines with banking compliance gates, Kubernetes manifests with NetworkPolicy isolation, Prometheus/Grafana monitoring, and a comprehensive pytest integration suite.

**Role:** DevOps Engineer (UK Bank — Data Platform)
**Company:** STACKSTUDIO DIGITAL LTD
**Rate:** £350–400/day | Inside IR35 | 6-month contract
**Reed:** https://www.reed.co.uk/jobs/devops-engineer/56598138

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│              AWS Banking Data Platform                   │
│                                                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐ │
│  │  MWAA    │  │ Lambda   │  │    S3    │  │  RDS   │ │
│  │ Airflow  │  │Functions │  │Data Lake │  │Postgres│ │
│  └──────────┘  └──────────┘  └──────────┘  └────────┘ │
│                                                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐             │
│  │   EKS    │  │CloudWatch│  │Databricks│             │
│  │Kubernetes│  │Monitoring│  │ Platform │             │
│  └──────────┘  └──────────┘  └──────────┘             │
└─────────────────────────────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────────────────┐
│              GitHub Actions CI/CD Pipeline               │
│  lint → unit-test → security-scan → deploy → verify     │
└─────────────────────────────────────────────────────────┘
```

---

## Repository Structure

```
stackstudio-uk-bank-devops-poc/
├── README.md
├── .gitignore
├── terraform/
│   ├── main.tf              # AWS data platform resources
│   ├── variables.tf         # Input variables
│   ├── outputs.tf           # Resource outputs
│   └── cloudformation/
│       └── mwaa-stack.yaml  # CloudFormation for MWAA Airflow
├── k8s/
│   ├── deployment.yaml      # Banking app deployment
│   ├── service.yaml         # Service exposure
│   └── network-policy.yaml  # NetworkPolicy isolation
├── dags/
│   └── banking_pipeline.py  # Sample Airflow DAG
├── .github/
│   └── workflows/
│       └── bank-devops-ci.yml  # CI/CD pipeline
├── monitoring/
│   └── prometheus-rules.yaml   # Alerting rules
├── scripts/
│   └── health_check.sh      # Infrastructure health check
└── tests/
    └── test_banking_devops.py  # 40+ pytest tests
```

---

## Key Capabilities Demonstrated

### 1. AWS Infrastructure as Code
- **Terraform**: EC2, S3, Lambda, RDS, EKS, MWAA, IAM
- **CloudFormation**: MWAA Airflow environment stack
- **GitOps**: environment-per-branch promotion (Dev → Staging → Prod)

### 2. Apache Airflow (MWAA) Data Pipeline Management
- MWAA environment provisioning via CloudFormation
- DAG deployment automation via S3 sync in CI/CD
- Airflow SLA monitoring and PagerDuty alerting

### 3. CI/CD Pipelines (GitHub Actions + Jenkins)
- Multi-stage pipeline: lint → test → security → deploy
- Banking compliance gates (change approval, audit logging)
- Automated Terraform plan and apply with approval gate
- Cost optimisation reporting integrated into pipeline

### 4. Kubernetes Manifests with NetworkPolicy
- EKS deployment with resource limits and health probes
- NetworkPolicy restricting ingress/egress for banking isolation
- Horizontal Pod Autoscaler for data processing workloads

### 5. Monitoring and Incident Response
- CloudWatch dashboards for AWS data platform metrics
- Prometheus alerting rules for SLA monitoring
- Incident runbook templates for on-call rotation

---

## Technologies

| Category | Tools |
|---|---|
| Cloud | AWS (EC2, S3, Lambda, RDS, EKS, MWAA) |
| IaC | Terraform, CloudFormation |
| Orchestration | Apache Airflow (MWAA) |
| Data Platform | Databricks, Spark |
| CI/CD | GitHub Actions, Jenkins |
| Containers | Kubernetes, Docker |
| Monitoring | Prometheus, Grafana, CloudWatch |
| Scripting | Python, Bash |
| Compliance | Banking change gates, audit logging |

---

## Quick Start

```bash
# Clone the repo
git clone https://github.com/saikirangvariganti/stackstudio-uk-bank-devops-poc.git
cd stackstudio-uk-bank-devops-poc

# Initialise Terraform
cd terraform
terraform init
terraform plan -var-file="dev.tfvars"

# Run tests
pip install pytest boto3 kubernetes apache-airflow
pytest tests/ -v
```

---

## Author

**Sai Kiran Goud Variganti** | Senior DevOps Engineer
GitHub: [saikirangvariganti](https://github.com/saikirangvariganti)
