import logging
from google.cloud import bigquery
from data_agent.constants import PROJECT_ID, DATASET_NAME

def get_table_description(table_name: str) -> str:
    """Fetches the description for a given table from BigQuery."""
    try:
        client = bigquery.Client(project=PROJECT_ID)
        table_id = f"{PROJECT_ID}.{DATASET_NAME}.{table_name}"
        table = client.get_table(table_id)  # Make an API request.
        return table.description if table.description else ""
    except Exception as e:
        logging.error(f"Error fetching table description for {table_name}: {e}")
        return ""

def get_total_rows(table_name: str) -> int:
    """Fetches the total number of rows for a given table from BigQuery."""
    try:
        client = bigquery.Client(project=PROJECT_ID)
        query = f"""
            SELECT COUNT(*) FROM `{PROJECT_ID}.{DATASET_NAME}.{table_name}`
        """
        query_job = client.query(query)  # Make an API request.
        results = query_job.result()  # Waits for the query to finish.
        for row in results:
            return row[0]
    except Exception as e:
        logging.error(f"Error fetching total rows for {table_name}: {e}")
        return 0

def get_total_column_count() -> int:
    """Fetches the total number of columns across all tables in the dataset from BigQuery."""
    try:
        client = bigquery.Client(project=PROJECT_ID)
        query = f"""
            SELECT
                count(*) as total_columns
            FROM
                `{PROJECT_ID}.{DATASET_NAME}.INFORMATION_SCHEMA.COLUMNS`
        """
        query_job = client.query(query)  # Make an API request.
        results = query_job.result()  # Waits for the query to finish.
        for row in results:
            return row.total_columns
    except Exception as e:
        logging.error(f"Error fetching total column count: {e}")
        return 0

def fetch_sample_data_for_single_table(table_name: str, num_rows: int = 3) -> list[dict]:
    """
    Fetches a few sample rows from a specific table in the dataset.

    Args:
        table_name: The name of the table to fetch data from.
        num_rows: The number of sample rows to fetch.

    Returns:
        A list of dictionaries representing the sample rows.
        Returns an empty list if no data can be fetched or an error occurs.
    """
    if not PROJECT_ID or not DATASET_NAME:
        logging.error("PROJECT_ID and DATASET_NAME must be configured in constants.py to fetch sample data.")
        return []
    try:
        client = bigquery.Client(project=PROJECT_ID)
    except Exception as e:
        logging.error(f"Failed to create BigQuery client for project {PROJECT_ID}: {e}", exc_info=True)
        return []

    full_table_name = f"{PROJECT_ID}.{DATASET_NAME}.{table_name}"
    try:
        logging.info(f"Fetching sample data for table (using list_rows): {full_table_name}")

        table_reference = bigquery.table.TableReference.from_string(full_table_name, default_project=PROJECT_ID)

        # Fetch rows using list_rows.
        rows_iterator = client.list_rows(table_reference, max_results=num_rows)

        table_sample_rows = [dict(row.items()) for row in rows_iterator]

        if not table_sample_rows:
            logging.info(f"No sample data found for table '{full_table_name}' using list_rows.")

        return table_sample_rows

    except Exception as e:
        logging.error(f"Error fetching sample data for table {full_table_name} using list_rows: {e}", exc_info=True)
        return []