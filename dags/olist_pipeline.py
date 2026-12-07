from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

PROJECT = "cd /opt/project && "

default_args = {
    "retries": 2,
    "retry_delay": timedelta(minutes=1),
}

with DAG(
    dag_id="olist_pipeline",
    description="Load Olist CSVs, build staging and marts, run data tests",
    start_date=datetime(2026, 12, 1),
    schedule="@daily",
    catchup=False,
    default_args=default_args,
    tags=["olist"],
) as dag:

    load_raw = BashOperator(
        task_id="load_raw",
        bash_command=PROJECT + "python src/load_raw.py",
    )

    build_staging = BashOperator(
        task_id="build_staging",
        bash_command=PROJECT + "python src/build_staging.py",
    )

    build_marts = BashOperator(
        task_id="build_marts",
        bash_command=PROJECT + "python src/build_marts.py",
    )

    data_tests = BashOperator(
        task_id="data_tests",
        bash_command=PROJECT + "python -m pytest -q -p no:cacheprovider tests",
        retries=0,
    )

    load_raw >> build_staging >> build_marts >> data_tests