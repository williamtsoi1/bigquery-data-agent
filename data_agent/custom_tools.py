# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.


import collections
from google.cloud import bigquery, dataplex_v1
from google.cloud.bigquery.table import TableReference 
from .constants import PROJECT_ID, DATASET_NAME, TABLE_NAMES, DATA_PROFILES_TABLE_FULL_ID, LOCATION, ASPECT_TYPE_ID
import time
import logging

# --- Logging Configuration ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(name)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


def execute_bigquery_query(sql_query: str) -> list[dict]:
    """
    Executes a given SQL query on Google BigQuery and returns the results as a list of dictionaries.
    Uses the globally (or module-level) defined PROJECT_ID constant.
    Includes detailed logging using the 'logging' module.

    Args:
        sql_query: The SQL query string to execute.

    Returns:
        A list of dictionaries representing the query results.
        Returns an empty list if the query returns no results or if an error occurs.
    """
    logger.info("--- Starting BigQuery query execution ---")
    start_time = time.time()

    try:
        client = bigquery.Client(project=PROJECT_ID)
        logger.info("BigQuery client created successfully.")

        # Execute the query
        logger.info(f"Submitting query to BigQuery...") # Replaced print, added truncation
        query_job = client.query(sql_query)

        # Waits for the query to finish and get results
        results = query_job.result()

        # Convert the results to a list of dictionaries
        logger.info("Processing results...")
        data = [dict(row.items()) for row in results]
        num_rows = len(data)

        end_time = time.time()
        duration = end_time - start_time
        logger.info(f"--- BigQuery query execution successful (Duration: {duration:.2f} seconds) ---")

        return data

    except Exception as e:
        end_time = time.time()
        duration = end_time - start_time
        # Log the error with traceback information using exc_info=True
        logger.error(
            f"--- BigQuery query execution failed after {duration:.2f} seconds ---",
            exc_info=True # This automatically adds exception info (like traceback)
        )

        return []

def get_table_ddl_strings() -> list[dict]:
    """
    Fetches the DDL strings, table type, and creation time
    for specified base tables, or all base tables if no list is provided,
    in the given Google BigQuery project and dataset.

    Args:
        project_id: The Google Cloud project ID.
        dataset_name: The BigQuery dataset ID.
        table_names_list: An optional list of table names. If provided, DDLs
                          will be fetched only for these tables. If None or empty,
                          DDLs for all base tables in the dataset will be fetched.

    Returns:
        A list of dictionaries, where each dictionary contains:
            - 'table_type': The type of the table (e.g., 'BASE TABLE').
            - 'creation_time': The timestamp of when the table was created.
            - 'ddl': The raw DDL string for the table.
        Returns an empty list if no tables are found or if an error occurs.
    """
    start_time = time.time()
    if TABLE_NAMES and len(TABLE_NAMES) > 0:
        logger.info(
            f"Starting to fetch DDL strings for specified tables in {PROJECT_ID}.{DATASET_NAME}: {TABLE_NAMES}"
        )
    else:
        logger.info(
            f"Starting to fetch DDL strings for all base tables in {PROJECT_ID}.{DATASET_NAME}"
        )

    all_table_ddls = []
    client = bigquery.Client(project=PROJECT_ID)

    # Base SQL query to fetch basic table information including the DDL string
    # We still select table_name for logging and potential internal use,
    # but it won't be in the final returned dictionary per user request.
    base_query = f"""
        SELECT
            table_catalog,
            table_schema,
            table_name, 
            table_type,
            creation_time,
            ddl  -- The DDL string for the table
        FROM
            `{PROJECT_ID}.{DATASET_NAME}.INFORMATION_SCHEMA.TABLES`
        WHERE
            table_type = 'BASE TABLE'  -- Target only base tables (excluding views, etc.)
    """

    # Add condition for specific table names if provided
    if TABLE_NAMES and len(TABLE_NAMES) > 0:
        # Format table names for the IN clause: ('table1', 'table2', ...)
        formatted_table_names = ", ".join([f"'{name}'" for name in TABLE_NAMES])
        base_query += f" AND table_name IN ({formatted_table_names})"

    base_query += " ORDER BY table_name;"
    final_query = base_query

    logger.debug(f"Executing BigQuery DDL query: {final_query}")

    try:
        query_job = client.query(final_query)
        results = query_job.result()  # Wait for the query to complete

        for row in results:
            if not row.ddl:
                logger.warning(f"DDL string is empty for table '{row.table_name}'. Skipping.") # row.table_name is available from query
                continue

            # Construct the dictionary with only the requested fields
            table_info = {
                "table_catalog": row.table_catalog,
                "table_schema": row.table_schema,
                "table_name": row.table_name,
                "table_type": row.table_type,
                "creation_time": row.creation_time,
                "ddl": row.ddl
            }
            all_table_ddls.append(table_info)

        end_time = time.time()
        duration = end_time - start_time
        logger.info(
            f"--- Successfully fetched DDL strings for {len(all_table_ddls)} tables (Duration: {duration:.2f} seconds) ---"
        )
        return all_table_ddls

    except Exception as e:
        end_time = time.time()
        duration = end_time - start_time
        logger.error(
            f"--- Failed to fetch DDL strings after {duration:.2f} seconds ---",
            exc_info=True  # Automatically add exception info (like traceback)
        )
        return []
    
def fetch_bigquery_data_profiles() -> list[dict]:
    """
    Fetches data profile information from a BigQuery table specified in constants.
    The target dataset, optional table names, and the source profiles table
    are defined in the .constants module (DATASET_NAME, TABLE_NAMES, DATA_PROFILES_TABLE_FULL_ID).

    Returns:
        A list of dictionaries, where each dictionary represents the data profile
        for a single column in a table. Returns an empty list if no profiles
        are found or if an error occurs.
    """
    start_time = time.time()
    # Use constants for dataset_name, table_names, and data_profiles_table_full_id
    dataset_name_to_filter = DATASET_NAME
    target_table_names = TABLE_NAMES
    profiles_table_id = DATA_PROFILES_TABLE_FULL_ID

    if not profiles_table_id: # Check if the ID is None or an empty string
        logger.info(
            "DATA_PROFILES_TABLE_FULL_ID is not configured. Skipping data profile fetching."
        )
        return [] # Return an empty list immediately    
    

    # Check if table_names list has elements to determine logging message
    if target_table_names and len(target_table_names) > 0:
        logger.info(
            f"Starting to fetch data profiles for tables {target_table_names} in dataset '{dataset_name_to_filter}' "
            f"from '{profiles_table_id}'."
        )
    else:
        logger.info(
            f"Starting to fetch data profiles for all tables in dataset '{dataset_name_to_filter}' "
            f"from '{profiles_table_id}'."
        )

    client = bigquery.Client(project=PROJECT_ID) 

    # Construct the SELECT clause with specific columns
    # Aliasing data_source fields for clarity in the output
    select_clause = """
        SELECT
            data_source.table_project_id AS source_table_project_id,
            data_source.dataset_id AS source_dataset_id,
            data_source.table_id AS source_table_id,
            column_name,
            column_type,
            column_mode,
            percent_null,
            percent_unique,
            min_string_length,
            max_string_length,
            average_string_length,
            min_value,
            max_value,
            average_value,
            standard_deviation,
            quartile_lower,
            quartile_median,
            quartile_upper,
            top_n,
            job_rows_scanned,
            job_end_time
    """

    from_clause = f"FROM `{profiles_table_id}`"
    
    # Initialize WHERE conditions and query parameters
    where_conditions = ["data_source.dataset_id = @dataset_name_param"]
    query_params = [
        bigquery.ScalarQueryParameter("dataset_name_param", "STRING", dataset_name_to_filter)
    ]

    # Add condition for specific table names if the list has elements
    if target_table_names and len(target_table_names) > 0:
        where_conditions.append("data_source.table_id IN UNNEST(@table_names_param)")
        query_params.append(
            bigquery.ArrayQueryParameter("table_names_param", "STRING", target_table_names)
        )

    where_clause = "WHERE " + " AND ".join(where_conditions)
    order_by_clause = "ORDER BY source_table_id, column_name" # Consistent ordering

    final_query = f"{select_clause}\n{from_clause}\n{where_clause}\n{order_by_clause};"

    logger.debug(f"Executing BigQuery data profiles query:\n{final_query}")

    job_config = bigquery.QueryJobConfig(query_parameters=query_params)
    
    profiles_data = []

    try:
        query_job = client.query(final_query, job_config=job_config)
        results = query_job.result()  # Wait for the query to complete

        for row in results:
            profiles_data.append(dict(row.items()))
        
        num_profiles_fetched = len(profiles_data)
        end_time = time.time()
        duration = end_time - start_time
        logger.info(
            f"--- Successfully fetched {num_profiles_fetched} column profiles "
            f"(Duration: {duration:.2f} seconds) ---"
        )
        return profiles_data

    except Exception as e:
        end_time = time.time()
        duration = end_time - start_time
        logger.error(
            f"--- Failed to fetch data profiles after {duration:.2f} seconds ---",
            exc_info=True  # Automatically add exception info (like traceback)
        )
        return []
    
def fetch_sample_data_for_tables(
    num_rows: int = 3
) -> list[dict]: 
    """
    Fetches a few sample rows from tables defined in constants (PROJECT_ID, DATASET_NAME, TABLE_NAMES),
    Args:
        num_rows: The number of sample rows to fetch for each table.
    Returns:
        A list of dictionaries, where each dictionary contains 'table_name' (fully qualified) 
        and 'sample_rows'. Returns an empty list if no data can be fetched or an error occurs.
    """
    sample_data_results: list[dict] = [] 
    
    # Use constants directly
    project_id = PROJECT_ID
    dataset_id = DATASET_NAME
    table_names_list = TABLE_NAMES

    if not project_id or not dataset_id:
        logger.error("PROJECT_ID and DATASET_NAME must be configured in constants.py to fetch sample data.")
        return sample_data_results
    try:
        client = bigquery.Client(project=project_id)
    except Exception as e:
        logger.error(f"Failed to create BigQuery client for project {project_id}: {e}", exc_info=True)
        return sample_data_results

    tables_to_fetch_samples_from_ids: list[str] = [] # Stores table_id strings for the target dataset, changed from List[str]

    if table_names_list and len(table_names_list) > 0: # If specific table names are provided in constants
        tables_to_fetch_samples_from_ids = table_names_list
        logger.info(f"Fetching sample data for specified tables in {project_id}.{dataset_id}: {table_names_list}")
    else: # If TABLE_NAMES in constants is empty, fetch for all tables in the dataset
        logger.info(f"Fetching sample data for all tables in dataset: {project_id}.{dataset_id}")
        try:
            dataset_ref = client.dataset(dataset_id, project=project_id)
            bq_tables = client.list_tables(dataset_ref)
            for bq_table in bq_tables:
                # Filter for base tables only
                if bq_table.table_type == 'TABLE':
                    tables_to_fetch_samples_from_ids.append(bq_table.table_id)
                else:
                    logger.info(f"Skipping non-base table: {bq_table.project}.{bq_table.dataset_id}.{bq_table.table_id} (Type: {bq_table.table_type})")
        except Exception as e:
            logger.error(f"Error listing tables for {project_id}.{dataset_id}: {e}", exc_info=True)
            return sample_data_results

    if not tables_to_fetch_samples_from_ids:
        logger.info(f"No tables identified to fetch samples from in {project_id}.{dataset_id}.")
        return sample_data_results

    for table_id_str in tables_to_fetch_samples_from_ids:
        full_table_name = f"{project_id}.{dataset_id}.{table_id_str}"
        try:
            logger.info(f"Fetching sample data for table (using list_rows): {full_table_name}")
            
            table_reference = TableReference.from_string(full_table_name, default_project=project_id)
            
            # Fetch rows using list_rows.
            # No selected_fields means all fields will be fetched.
            rows_iterator = client.list_rows(table_reference, max_results=num_rows)
            
            table_sample_rows = [dict(row.items()) for row in rows_iterator]
            
            if table_sample_rows:
                sample_data_results.append({
                    "table_name": full_table_name,
                    "sample_rows": table_sample_rows
                })
            else:
                logger.info(f"No sample data found for table '{full_table_name}' using list_rows.")
        except Exception as e:
            logger.error(f"Error fetching sample data for table {full_table_name} using list_rows: {e}", exc_info=True)
            # Continue processing other tables if one fails
            continue
            
    return sample_data_results

# --- function to fetch join aspects ---
def fetch_join_aspects() -> list[dict]: # Removed arguments
    """
    Fetches specified Dataplex Aspects for BigQuery table entries using constants.
    If TABLE_NAMES constant is empty, attempts to fetch for all tables in the DATASET_NAME.
    """
    # Use constants directly
    project_id_val = PROJECT_ID
    location_val = LOCATION
    dataset_id_val = DATASET_NAME
    table_names_val = TABLE_NAMES # This is a list from constants
    aspect_type_id_val=ASPECT_TYPE_ID

    logger.info(
        f"Fetching join aspects for project='{project_id_val}', location='{location_val}', "
        f"dataset='{dataset_id_val}', tables='{table_names_val if table_names_val else 'All'}', "
        f"aspect_type_id='{aspect_type_id_val}'"
    )
    all_join_aspects_data: list[dict] = []
    
    if not all([project_id_val, location_val, dataset_id_val, aspect_type_id_val]):
        logger.error("One or more required constants (PROJECT_ID, LOCATION, DATASET_NAME, ASPECT_TYPE_ID) are not set.")
        return all_join_aspects_data

    try:
        # Use synchronous client for potentially simpler integration in existing sync code
        client = dataplex_v1.CatalogServiceClient()
    except Exception as e:
        logger.error(f"Failed to create Dataplex CatalogServiceClient: {e}", exc_info=True)
        return all_join_aspects_data

    full_aspect_type_path = client.aspect_type_path(project_id_val, location_val, aspect_type_id_val)
    entry_group_name = f"projects/{project_id_val}/locations/{location_val}/entryGroups/@bigquery" # Common for BQ auto-discovery

    target_entry_names: list[str] = []

    if table_names_val and len(table_names_val) > 0:
        for table_name in table_names_val:
            entry_id_for_bq = f"bigquery.googleapis.com/projects/{project_id_val}/datasets/{dataset_id_val}/tables/{table_name}"
            target_entry_names.append(f"{entry_group_name}/entries/{entry_id_for_bq}")
    else:
        logger.info(f"Listing all entries in entry group '{entry_group_name}' to find tables in dataset '{dataset_id_val}'.")
        try:
            list_entries_request = dataplex_v1.ListEntriesRequest(parent=entry_group_name)
            for entry in client.list_entries(request=list_entries_request):
                target_entry_names.append(entry.name)
        except Exception as e:
            logger.error(f"Error listing entries for entry group {entry_group_name}: {e}", exc_info=True)

    if not target_entry_names:
        logger.info("No target entries identified for fetching aspects.")
        return all_join_aspects_data

    for entry_name in target_entry_names:
        try:
            logger.debug(f"Getting entry: {entry_name} with aspect type: {full_aspect_type_path}")
            get_entry_request = dataplex_v1.GetEntryRequest(
                name=entry_name,
                view=dataplex_v1.EntryView.CUSTOM,
                aspect_types=[full_aspect_type_path]
            )
            entry = client.get_entry(request=get_entry_request)

            retrieved_aspect_object = None
            if entry.aspects:
                # Iterate through the returned aspects. The key might use project number.
                # The value (Aspect object) contains aspect_type with project number.
                for aspect_key_in_map, aspect_val_object in entry.aspects.items():
                    # We check if the suffix of the aspect_type in the value matches our target.
                    # This handles discrepancies between project_id and project_number in the path.
                    if aspect_val_object.aspect_type.endswith(f"locations/{location_val}/aspectTypes/{aspect_type_id_val}"):
                        retrieved_aspect_object = aspect_val_object
                        logger.debug(f"Found requested aspect for entry '{entry_name}'. Key in map: '{aspect_key_in_map}'. Aspect type in value: '{aspect_val_object.aspect_type}'")
                        break
                
                if not retrieved_aspect_object and entry.aspects:
                    # Fallback if no exact suffix match but aspects were returned (should be rare if GetEntryRequest filter works)
                    logger.warning(f"Could not definitively match aspect by suffix for entry '{entry_name}'. Taking the first aspect. Available keys: {list(entry.aspects.keys())}")
                    retrieved_aspect_object = list(entry.aspects.values())[0]

            if retrieved_aspect_object:
                aspect = retrieved_aspect_object 
                aspect_data_dict = {}
                
                if hasattr(aspect, 'data') and aspect.data:
                    for key, value_wrapper_proto in aspect.data.items():
                        aspect_data_dict[key]=convert_proto_to_dict(value_wrapper_proto)

                simple_table_name=""
                entity_parts = entry_name.split('/')
                if len(entity_parts) >= 7 and \
                    entity_parts[8] == 'projects' and \
                    entity_parts[10] == 'datasets' and \
                    entity_parts[12] == 'tables':
        
                        project_id = entity_parts[9]
                        dataset_id = entity_parts[11]
                        table_name = entity_parts[13]

                        simple_table_name =f"{project_id}.{dataset_id}.{table_name}"
                else:
                    # Handling logic for unexpected formats.
                    logger.info(f"Invalid path format, cannot extract full name : {entry_name}")
                    simple_table_name = entity_parts[-1]

                all_join_aspects_data.append({
                    "source_table_name": simple_table_name, 
                    #"source_table_entry_name": entry_name,
                    "join_info": aspect_data_dict 
                })

                logger.debug(f"Successfully fetched aspect '{aspect_type_id_val}' for entry '{entry_name}'.")
            else:
                logger.debug(f"Aspect '{aspect_type_id_val}' not found for entry '{entry_name}'.")

        except Exception as e:
            logger.error(f"Error fetching aspect for entry {entry_name}: {e}", exc_info=True)
            continue 

    logger.info(f"Finished fetching join aspects. Found {len(all_join_aspects_data)} aspects.")
    return all_join_aspects_data

def convert_proto_to_dict(obj):
    # if the type is MapComposite 
    if isinstance(obj, collections.abc.MutableMapping):
        return {k: convert_proto_to_dict(v) for k, v in obj.items()}
    # if the type is list or tuple (in case MapComposite is in list or tuple)
    elif isinstance(obj, (list, tuple)):
        return [convert_proto_to_dict(elem) for elem in obj]
    # All other types
    else:
        return obj