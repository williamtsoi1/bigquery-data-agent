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

import datetime
import logging, json, yaml, os
from .custom_tools import execute_bigquery_query, get_table_ddl_strings, fetch_bigquery_data_profiles, fetch_sample_data_for_tables, fetch_join_aspects
from .constants import PROJECT_ID, DATASET_NAME, TABLE_NAMES

# --- Logging Configuration ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(name)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# --- Load Instructions from YAML ---
INSTRUCTIONS_YAML_PATH = os.path.join(os.path.dirname(__file__), 'instructions.yaml')

def load_instructions_from_yaml(file_path: str) -> str:
    """Loads instruction sections from a YAML file and combines them."""
    try:
        with open(file_path, 'r') as f:
            instructions_data = yaml.safe_load(f)
        
        # Define the order of sections based on the consolidated YAML structure
        section_order = [
            'introduction',
            'workflow_steps',
            'schema_context',
            'join_information',
            'tables_columns_information',
            'data_profile_information',
            'sample_data_information',
            'table_specific_notes',
            'few_shot_examples',
            'conclusion'
        ]
        
        # Combine sections in the defined order
        combined_instructions = "\n".join(instructions_data.get(section, '') for section in section_order)
        return combined_instructions
    except FileNotFoundError:
        logger.error(f"Instructions YAML file not found at: {file_path}")
        return "Error: Instructions file not found."
    except yaml.YAMLError as e:
        logger.error(f"Error parsing instructions YAML file: {e}")
        return "Error: Could not parse instructions file."
    except Exception as e:
        logger.error(f"An unexpected error occurred while loading instructions: {e}")
        return "Error: An unexpected error occurred while loading instructions."

# Load the base template when the module is imported
BASE_INSTRUCTION_TEMPLATE = load_instructions_from_yaml(INSTRUCTIONS_YAML_PATH)

def json_serial_default(obj):
    """JSON serializer for objects not serializable by default json code"""
    if isinstance(obj, (datetime.date, datetime.datetime)):
        return obj.isoformat()
    # Add other custom serializers here if needed, e.g., for Decimal
    # elif isinstance(obj, decimal.Decimal):
    #     return float(obj)
    raise TypeError (f"Type {type(obj)} not serializable")

def return_instructions_bigquery() -> str:
    """
    Fetches DDLs, data profiles (conditionally sample data), join aspects, formats them,
    and injects them into the instruction template loaded from YAML.
    """
    # Check if the base template was loaded correctly
    if "Error:" in BASE_INSTRUCTION_TEMPLATE:
        return BASE_INSTRUCTION_TEMPLATE # Return the error message

    # 1. Fetch DDLs
    table_ddls_raw = get_table_ddl_strings()
    
    # --- Formatting logic for DDLs ---
    if not table_ddls_raw:
        table_ddls_string_for_prompt = "Table DDL information is not available."
    else:
        formatted_ddls = [f"```sql\n{ddl_info['ddl']}\n```" for ddl_info in table_ddls_raw if ddl_info.get('ddl')]
        table_ddls_string_for_prompt = "\n\n".join(formatted_ddls) if formatted_ddls else "No DDLs found in the provided list."

    # 2. Fetch Data Profiles
    data_profiles_raw = fetch_bigquery_data_profiles()

    data_profiles_string_for_prompt = ""
    samples_string_for_prompt = ""

    if data_profiles_raw: # If data profiles are available
        logger.info(f"Data profiles found ({len(data_profiles_raw)} entries). Formatting for prompt.")
        # --- Formatting logic for data profiles ---
        formatted_profiles = []
        for profile in data_profiles_raw:
            try:
                # Use json_serial_default to handle date/datetime objects
                profile_str = json.dumps(profile, indent=2, ensure_ascii=False, default=json_serial_default)
            except TypeError as e:
                logger.warning(f"Could not serialize profile part: {e}. Profile: {profile}")
                profile_str = f"Profile for column '{profile.get('source_column_name', profile.get('column_name'))}' in table '{profile.get('source_table_id')}' contains non-serializable data."

            column_key = profile.get('source_column_name', profile.get('column_name'))
            table_key = profile.get('source_table_id')
            formatted_profiles.append(f"Data profile for column '{column_key}' in table '{table_key}':\n{profile_str}")
        
        data_profiles_string_for_prompt = "\n\n---\n\n".join(formatted_profiles) if formatted_profiles else "Data profiles were processed but no displayable content was generated."
        
        samples_string_for_prompt = "Full data profiles are provided; sample data section is omitted for brevity in this context. If needed, sample data can be fetched for specific tables based on constants."
    else: # If data profiles are not available, fetch sample data based on constants
        logger.info("Data profiles not found. Attempting to fetch sample data based on constants...")
        data_profiles_string_for_prompt = "Data profile information is not available. Please refer to the sample data below."
        
        # fetch_sample_data_for_tables uses constants (PROJECT_ID, DATASET_NAME, TABLE_NAMES) internally
        sample_data_raw = fetch_sample_data_for_tables(num_rows=3)
        
        # --- Formatting logic for sample data ---
        if sample_data_raw:
            logger.info(f"Sample data fetched ({len(sample_data_raw)} tables). Formatting for prompt.")
            formatted_samples = []
            for item in sample_data_raw:
                try:
                    # Use json_serial_default to handle date/datetime objects
                    sample_rows_str = json.dumps(item['sample_rows'], indent=2, ensure_ascii=False, default=json_serial_default)
                except TypeError as e:
                    logger.warning(f"Could not serialize sample_rows for table {item.get('table_name')}: {e}. Sample rows: {item.get('sample_rows')}")
                    sample_rows_str = f"Sample rows for table {item.get('table_name')} contain non-serializable data."

                formatted_samples.append(
                    f"**Sample Data for table `{item['table_name']}` (first {len(item.get('sample_rows',[]))} rows):**\n" # Dynamically show row count
                    f"```json\n{sample_rows_str}\n```"
                )
            samples_string_for_prompt = "\n\n---\n\n".join(formatted_samples)
        else:
            logger.warning(f"Could not fetch sample data for the target scope: {PROJECT_ID}.{DATASET_NAME} (Tables: {TABLE_NAMES if TABLE_NAMES else 'All'}).")
            samples_string_for_prompt = f"Could not fetch sample data for the target scope: {PROJECT_ID}.{DATASET_NAME} (Tables: {TABLE_NAMES if TABLE_NAMES else 'All'})."
            
    # 3. Fetch Join Aspects
    # fetch_join_aspects uses constants (PROJECT_ID, LOCATION, DATASET_NAME, TABLE_NAMES, ASPECT_TYPE_ID) internally
    join_aspects_raw = fetch_join_aspects()
    join_aspects_string_for_prompt = ""
    if join_aspects_raw:
        logger.info(f"Join aspects found ({len(join_aspects_raw)} entries). Formatting for prompt.")
        formatted_join_aspects = []
        for aspect_item in join_aspects_raw:
            try:
                # The 'join_info' should already be a dict after conversion in fetch_join_aspects
                aspect_str = json.dumps(aspect_item.get('join_info'), indent=2, ensure_ascii=False, default=json_serial_default)
                formatted_join_aspects.append(
                    f"Join aspect for table `{aspect_item.get('source_table_name', aspect_item.get('source_table_entry_name'))}`:\n"
                    f"```json\n{aspect_str}\n```"
                )
            except TypeError as e:
                logger.warning(f"Could not serialize join aspect: {e}. Aspect item: {aspect_item}")
                formatted_join_aspects.append(
                    f"Join aspect for table `{aspect_item.get('source_table_name', aspect_item.get('source_table_entry_name'))}` contains non-serializable data."
                )
        join_aspects_string_for_prompt = "\n\n---\n\n".join(formatted_join_aspects) if formatted_join_aspects else "No displayable join aspect information found."
    else:
        logger.info("No join aspects found. SQL generation will rely on fallback logic or user clarification for joins.")
        join_aspects_string_for_prompt = "Join relationship aspects are not available. The agent will attempt to infer joins based on CRITICAL JOINING LOGIC & CONTEXT (Fallback) or ask for clarification if needed."
      
    # 4. Format the final instruction string using the template loaded from YAML
    final_instruction = BASE_INSTRUCTION_TEMPLATE.format(
        table_ddls=table_ddls_string_for_prompt,
        data_profiles=data_profiles_string_for_prompt,
        samples=samples_string_for_prompt,
        join_aspects=join_aspects_string_for_prompt
    )
    
    return final_instruction