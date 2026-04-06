"""
Banking Data Pipeline DAG — STACKSTUDIO UK Bank Data Platform
Demonstrates Airflow (MWAA) DAG for banking data ingestion and processing.
"""
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.providers.amazon.aws.operators.lambda_function import LambdaInvokeFunctionOperator
from airflow.providers.amazon.aws.hooks.s3 import S3Hook

default_args = {
    "owner": "data-platform-team",
    "depends_on_past": False,
    "start_date": datetime(2026, 1, 1),
    "email_on_failure": True,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "sla": timedelta(hours=2),
}

dag = DAG(
    "banking_data_pipeline",
    default_args=default_args,
    description="Banking data ingestion and processing pipeline",
    schedule_interval="0 6 * * 1-5",  # Weekdays at 6am
    catchup=False,
    tags=["banking", "data-platform", "production"],
    doc_md="""
    # Banking Data Pipeline

    This DAG orchestrates the daily banking data ingestion workflow:
    1. Extract transaction data from source systems
    2. Validate data quality and schema
    3. Transform and load to data lake (S3)
    4. Invoke Lambda for downstream processing
    5. Run data quality checks
    6. Notify on completion
    """,
)


def validate_source_systems(**context):
    """Check source system availability before processing."""
    import boto3
    s3 = boto3.client("s3", region_name="eu-west-2")
    bucket = context["dag_run"].conf.get("source_bucket", "bank-data-source")
    response = s3.head_bucket(Bucket=bucket)
    print(f"Source bucket validated: {bucket}")
    return {"status": "ok", "bucket": bucket}


def extract_transaction_data(**context):
    """Extract transaction data from source S3 bucket."""
    run_date = context["ds"]
    print(f"Extracting transaction data for {run_date}")
    # In production: read from source system, validate schema, write to staging
    return {"records_extracted": 50000, "run_date": run_date}


def run_data_quality_checks(**context):
    """Run data quality validation checks."""
    ti = context["task_instance"]
    extract_result = ti.xcom_pull(task_ids="extract_data")
    records = extract_result.get("records_extracted", 0)
    if records < 1000:
        raise ValueError(f"Data quality FAIL: only {records} records extracted (minimum 1000)")
    print(f"Data quality PASS: {records} records validated")
    return {"status": "pass", "records_validated": records}


def load_to_data_lake(**context):
    """Load validated data to S3 data lake."""
    run_date = context["ds"]
    print(f"Loading data to s3://bank-data-lake/transactions/date={run_date}/")
    return {"status": "loaded", "path": f"transactions/date={run_date}/"}


def send_notification(**context):
    """Send pipeline completion notification."""
    ti = context["task_instance"]
    print(f"Pipeline completed successfully for {context['ds']}")


with dag:
    validate_sources = PythonOperator(
        task_id="validate_source_systems",
        python_callable=validate_source_systems,
    )

    extract_data = PythonOperator(
        task_id="extract_data",
        python_callable=extract_transaction_data,
    )

    quality_check = PythonOperator(
        task_id="data_quality_check",
        python_callable=run_data_quality_checks,
    )

    load_data = PythonOperator(
        task_id="load_to_data_lake",
        python_callable=load_to_data_lake,
    )

    invoke_lambda = LambdaInvokeFunctionOperator(
        task_id="invoke_processing_lambda",
        function_name="production-bank-data-processor",
        payload='{"action": "process", "source": "airflow"}',
        aws_conn_id="aws_default",
    )

    notify = PythonOperator(
        task_id="send_completion_notification",
        python_callable=send_notification,
    )

    validate_sources >> extract_data >> quality_check >> load_data >> invoke_lambda >> notify
