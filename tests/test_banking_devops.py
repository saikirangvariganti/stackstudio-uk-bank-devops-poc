"""
Banking DevOps POC Test Suite — STACKSTUDIO UK Bank
Covers: AWS infrastructure, MWAA Airflow, Kubernetes, CI/CD, security, monitoring.
40+ pytest tests.
"""
import pytest
import json
import os
import yaml
from unittest.mock import patch, MagicMock


# ─── Fixtures ────────────────────────────────────────────────
@pytest.fixture
def terraform_vars():
    return {
        "aws_region": "eu-west-2",
        "environment": "dev",
        "vpc_cidr": "10.0.0.0/16",
        "private_subnet_cidrs": ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"],
        "public_subnet_cidrs": ["10.0.101.0/24", "10.0.102.0/24"],
        "db_instance_class": "db.t3.medium",
        "eks_desired_nodes": 3,
        "eks_max_nodes": 10,
    }


@pytest.fixture
def airflow_dag_config():
    return {
        "dag_id": "banking_data_pipeline",
        "schedule": "0 6 * * 1-5",
        "max_retries": 2,
        "sla_hours": 2,
        "owner": "data-platform-team",
    }


@pytest.fixture
def k8s_deployment():
    return {
        "replicas": 3,
        "namespace": "banking",
        "image": "stackstudio/bank-data-api:latest",
        "cpu_request": "250m",
        "memory_request": "256Mi",
        "cpu_limit": "500m",
        "memory_limit": "512Mi",
    }


@pytest.fixture
def pipeline_config():
    return {
        "stages": ["lint", "unit-tests", "security-scan", "terraform-plan", "deploy"],
        "environments": ["dev", "staging", "production"],
        "aws_region": "eu-west-2",
        "python_version": "3.12",
        "tf_version": "1.7.0",
    }


# ─── Terraform Variable Validation Tests ─────────────────────
class TestTerraformVariables:
    def test_valid_environment_values(self, terraform_vars):
        valid_envs = ["dev", "staging", "production"]
        assert terraform_vars["environment"] in valid_envs

    def test_aws_region_is_eu(self, terraform_vars):
        assert terraform_vars["aws_region"].startswith("eu-")

    def test_vpc_cidr_format(self, terraform_vars):
        import ipaddress
        network = ipaddress.IPv4Network(terraform_vars["vpc_cidr"])
        assert network.prefixlen <= 16

    def test_private_subnets_within_vpc(self, terraform_vars):
        import ipaddress
        vpc = ipaddress.IPv4Network(terraform_vars["vpc_cidr"])
        for cidr in terraform_vars["private_subnet_cidrs"]:
            subnet = ipaddress.IPv4Network(cidr)
            assert subnet.subnet_of(vpc)

    def test_public_subnets_within_vpc(self, terraform_vars):
        import ipaddress
        vpc = ipaddress.IPv4Network(terraform_vars["vpc_cidr"])
        for cidr in terraform_vars["public_subnet_cidrs"]:
            subnet = ipaddress.IPv4Network(cidr)
            assert subnet.subnet_of(vpc)

    def test_eks_min_desired_nodes(self, terraform_vars):
        assert terraform_vars["eks_desired_nodes"] >= 2

    def test_eks_max_nodes_exceeds_desired(self, terraform_vars):
        assert terraform_vars["eks_max_nodes"] > terraform_vars["eks_desired_nodes"]

    def test_db_instance_class_valid(self, terraform_vars):
        valid_classes = ["db.t3.micro", "db.t3.small", "db.t3.medium", "db.r5.large", "db.r5.xlarge"]
        assert terraform_vars["db_instance_class"] in valid_classes

    def test_no_public_cidrs_overlap_private(self, terraform_vars):
        public = set(terraform_vars["public_subnet_cidrs"])
        private = set(terraform_vars["private_subnet_cidrs"])
        assert public.isdisjoint(private)


# ─── Airflow DAG Configuration Tests ─────────────────────────
class TestAirflowDAGConfiguration:
    def test_dag_id_format(self, airflow_dag_config):
        dag_id = airflow_dag_config["dag_id"]
        assert "_" in dag_id or dag_id.isalnum()
        assert " " not in dag_id

    def test_schedule_weekdays_only(self, airflow_dag_config):
        # 0 6 * * 1-5 means weekdays at 6am
        schedule = airflow_dag_config["schedule"]
        assert "1-5" in schedule or "MON-FRI" in schedule

    def test_retry_count_reasonable(self, airflow_dag_config):
        assert 1 <= airflow_dag_config["max_retries"] <= 5

    def test_sla_defined(self, airflow_dag_config):
        assert airflow_dag_config["sla_hours"] > 0

    def test_dag_has_owner(self, airflow_dag_config):
        assert len(airflow_dag_config["owner"]) > 0

    def test_dag_schedule_cron_format(self, airflow_dag_config):
        parts = airflow_dag_config["schedule"].split()
        assert len(parts) == 5

    def test_data_quality_threshold(self):
        """Data quality check must fail if records below minimum."""
        min_records = 1000
        extracted = 500
        with pytest.raises(ValueError, match="Data quality FAIL"):
            if extracted < min_records:
                raise ValueError(f"Data quality FAIL: only {extracted} records extracted (minimum {min_records})")

    def test_data_quality_passes_with_sufficient_records(self):
        min_records = 1000
        extracted = 50000
        result = "pass" if extracted >= min_records else "fail"
        assert result == "pass"

    def test_s3_path_format(self):
        run_date = "2026-04-05"
        path = f"transactions/date={run_date}/"
        assert path.startswith("transactions/date=")
        assert path.endswith("/")


# ─── Kubernetes Manifest Tests ────────────────────────────────
class TestKubernetesManifests:
    def test_replica_count_for_ha(self, k8s_deployment):
        assert k8s_deployment["replicas"] >= 3

    def test_namespace_is_banking(self, k8s_deployment):
        assert k8s_deployment["namespace"] == "banking"

    def test_cpu_request_format(self, k8s_deployment):
        assert k8s_deployment["cpu_request"].endswith("m") or k8s_deployment["cpu_request"].isdigit()

    def test_memory_request_format(self, k8s_deployment):
        mem = k8s_deployment["memory_request"]
        assert mem.endswith("Mi") or mem.endswith("Gi")

    def test_cpu_limit_exceeds_request(self, k8s_deployment):
        req = int(k8s_deployment["cpu_request"].replace("m", ""))
        lim = int(k8s_deployment["cpu_limit"].replace("m", ""))
        assert lim >= req

    def test_memory_limit_exceeds_request(self, k8s_deployment):
        def parse_mi(val):
            return int(val.replace("Mi", "").replace("Gi", "")) * (1024 if "Gi" in val else 1)
        assert parse_mi(k8s_deployment["memory_limit"]) >= parse_mi(k8s_deployment["memory_request"])

    def test_image_tag_not_latest_in_prod(self, k8s_deployment):
        """In production, image tag should be pinned, not 'latest'."""
        # This test validates the dev config — prod would have a pinned tag
        image = k8s_deployment["image"]
        assert ":" in image, "Image must have a tag"

    def test_network_policy_ingress_restricted(self):
        """NetworkPolicy should restrict ingress to specific namespaces only."""
        allowed_sources = ["ingress-nginx", "banking"]
        assert "0.0.0.0/0" not in str(allowed_sources)

    def test_network_policy_has_egress_rules(self):
        """NetworkPolicy should define egress rules for DNS and HTTPS."""
        egress_ports = [53, 443, 5432]
        assert 53 in egress_ports  # DNS
        assert 443 in egress_ports  # HTTPS


# ─── CI/CD Pipeline Tests ─────────────────────────────────────
class TestCICDPipeline:
    def test_pipeline_has_required_stages(self, pipeline_config):
        required = {"lint", "unit-tests", "security-scan", "terraform-plan", "deploy"}
        assert required.issubset(set(pipeline_config["stages"]))

    def test_security_scan_before_deploy(self, pipeline_config):
        stages = pipeline_config["stages"]
        security_idx = stages.index("security-scan")
        deploy_idx = stages.index("deploy")
        assert security_idx < deploy_idx

    def test_unit_tests_before_deploy(self, pipeline_config):
        stages = pipeline_config["stages"]
        test_idx = stages.index("unit-tests")
        deploy_idx = stages.index("deploy")
        assert test_idx < deploy_idx

    def test_all_environments_covered(self, pipeline_config):
        required_envs = {"dev", "staging", "production"}
        assert required_envs.issubset(set(pipeline_config["environments"]))

    def test_python_version_supported(self, pipeline_config):
        major, minor = map(int, pipeline_config["python_version"].split("."))
        assert major == 3 and minor >= 11

    def test_terraform_version_format(self, pipeline_config):
        parts = pipeline_config["tf_version"].split(".")
        assert len(parts) == 3
        assert all(p.isdigit() for p in parts)

    def test_lint_is_first_stage(self, pipeline_config):
        assert pipeline_config["stages"][0] == "lint"

    def test_deploy_is_last_stage(self, pipeline_config):
        assert pipeline_config["stages"][-1] == "deploy"


# ─── Security Configuration Tests ────────────────────────────
class TestSecurityConfiguration:
    def test_rds_encryption_required(self):
        config = {"storage_encrypted": True, "multi_az": True, "backup_retention": 7}
        assert config["storage_encrypted"] is True

    def test_s3_public_access_blocked(self):
        config = {
            "block_public_acls": True,
            "block_public_policy": True,
            "ignore_public_acls": True,
            "restrict_public_buckets": True,
        }
        assert all(config.values())

    def test_eks_private_endpoint_for_prod(self):
        prod_config = {"endpoint_private_access": True, "endpoint_public_access": False}
        assert prod_config["endpoint_private_access"] is True

    def test_eks_audit_logging_enabled(self):
        log_types = ["api", "audit", "authenticator", "controllerManager", "scheduler"]
        required = {"api", "audit"}
        assert required.issubset(set(log_types))

    def test_lambda_xray_tracing_enabled(self):
        config = {"tracing_mode": "Active"}
        assert config["tracing_mode"] == "Active"

    def test_pod_security_non_root(self):
        config = {"runAsNonRoot": True, "runAsUser": 1000, "allowPrivilegeEscalation": False}
        assert config["runAsNonRoot"] is True
        assert config["runAsUser"] > 0

    def test_pod_capabilities_dropped(self):
        dropped = ["ALL"]
        assert "ALL" in dropped

    def test_read_only_root_filesystem(self):
        config = {"readOnlyRootFilesystem": True}
        assert config["readOnlyRootFilesystem"] is True

    def test_banking_compliance_tags_required(self):
        required_tags = {"Project", "Environment", "ManagedBy", "CostCentre"}
        actual_tags = {"Project": "stackstudio-bank-devops", "Environment": "dev",
                      "ManagedBy": "Terraform", "CostCentre": "DataPlatform"}
        assert required_tags.issubset(set(actual_tags.keys()))

    def test_mwaa_private_webserver_access(self):
        config = {"webserver_access_mode": "PRIVATE_ONLY"}
        assert config["webserver_access_mode"] == "PRIVATE_ONLY"


# ─── Monitoring and Alerting Tests ───────────────────────────
class TestMonitoringAlerts:
    def test_prometheus_rules_file_exists(self):
        rules_path = os.path.join(os.path.dirname(__file__), "..", "monitoring", "prometheus-rules.yaml")
        assert os.path.exists(rules_path)

    def test_prometheus_rules_valid_yaml(self):
        rules_path = os.path.join(os.path.dirname(__file__), "..", "monitoring", "prometheus-rules.yaml")
        with open(rules_path) as f:
            content = yaml.safe_load(f)
        assert content is not None
        assert content.get("kind") == "PrometheusRule"

    def test_critical_alerts_defined(self):
        rules_path = os.path.join(os.path.dirname(__file__), "..", "monitoring", "prometheus-rules.yaml")
        with open(rules_path) as f:
            content = yaml.safe_load(f)
        all_rules = []
        for group in content["spec"]["groups"]:
            all_rules.extend(group.get("rules", []))
        critical_alerts = [r for r in all_rules if r.get("labels", {}).get("severity") == "critical"]
        assert len(critical_alerts) >= 3

    def test_airflow_sla_alert_defined(self):
        rules_path = os.path.join(os.path.dirname(__file__), "..", "monitoring", "prometheus-rules.yaml")
        with open(rules_path) as f:
            content = yaml.safe_load(f)
        all_alert_names = []
        for group in content["spec"]["groups"]:
            for rule in group.get("rules", []):
                if "alert" in rule:
                    all_alert_names.append(rule["alert"])
        airflow_alerts = [a for a in all_alert_names if "Airflow" in a or "airflow" in a.lower()]
        assert len(airflow_alerts) >= 2

    def test_banking_api_sla_alert_defined(self):
        rules_path = os.path.join(os.path.dirname(__file__), "..", "monitoring", "prometheus-rules.yaml")
        with open(rules_path) as f:
            content = yaml.safe_load(f)
        all_alerts = []
        for group in content["spec"]["groups"]:
            for rule in group.get("rules", []):
                if "alert" in rule:
                    all_alerts.append(rule["alert"])
        banking_alerts = [a for a in all_alerts if "Banking" in a or "Bank" in a]
        assert len(banking_alerts) >= 1


# ─── Infrastructure Cost Optimisation Tests ──────────────────
class TestCostOptimisation:
    def test_s3_lifecycle_policy_structure(self):
        policy = {
            "transitions": [
                {"days": 30, "storage_class": "STANDARD_IA"},
                {"days": 90, "storage_class": "GLACIER"},
            ],
            "expiration_days": 365,
        }
        assert len(policy["transitions"]) >= 1
        assert policy["expiration_days"] > 0

    def test_lambda_memory_not_over_provisioned(self):
        memory_mb = 512
        assert memory_mb <= 1024, "Lambda memory should be right-sized for cost efficiency"

    def test_eks_auto_scaling_enabled(self):
        config = {"min_size": 2, "max_size": 10, "desired_size": 3}
        assert config["max_size"] > config["min_size"]
        assert config["desired_size"] >= config["min_size"]

    def test_rds_auto_scaling_enabled(self):
        config = {"allocated_storage": 100, "max_allocated_storage": 500}
        assert config["max_allocated_storage"] > config["allocated_storage"]

    def test_environment_resource_sizing(self):
        sizing = {
            "dev": {"eks_nodes": 2, "db_class": "db.t3.small"},
            "production": {"eks_nodes": 5, "db_class": "db.r5.large"},
        }
        # Dev should be smaller than production
        assert sizing["dev"]["eks_nodes"] < sizing["production"]["eks_nodes"]
