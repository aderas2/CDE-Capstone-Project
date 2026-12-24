FROM apache/airflow:2.10.5

USER airflow

COPY requirements.txt /requirements.txt

# Install Airflow with its official version-matched constraints first.
# The Airflow 2.10.5 constraints pin PyArrow 19.0.0, which contains a
# Parquet size-statistics reader bug. Install project dependencies in a
# separate step so PyArrow 19.0.1 can safely override that pin.
RUN pip install --no-cache-dir \
    "apache-airflow==2.10.5" \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-2.10.5/constraints-3.12.txt"

# Install project dependencies without applying Airflow's constraints.
# Keep Airflow and its SQLAlchemy dependency pinned to compatible versions.
RUN pip install --no-cache-dir \
    "apache-airflow==2.10.5" \
    -r /requirements.txt
