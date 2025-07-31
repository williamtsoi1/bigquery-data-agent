# BigQuery Data Agent

![](assets/archi.png)

This project contains a configurable and deployable AI agent built with the Google Agent Development Kit (ADK). The agent is designed to answer natural language questions about data stored in Google BigQuery by dynamically generating and executing SQL queries.

It can be configured to point to different BigQuery datasets, making it a reusable framework for various data analysis use cases. When deployed, it can automatically register itself with a specified **Agentspace** application.

## Table of Contents
- [Prerequisites](#prerequisites)
- [How It Works](#how-it-works)
- [Key Files and Directories](#key-files-and-directories)
- [Scripts and Deployment Internals](#scripts-and-deployment-internals)
- [Dynamic Prompt Construction](#dynamic-prompt-construction)
- [Data Preparation: The Key to Accuracy](#data-preparation-the-key-to-accuracy)
- [Enabling Authorization (OAuth 2.0)](#enabling-authorization-oauth-20)
- [Running the Agent Locally (for Testing)](#running-the-agent-locally-for-testing)
- [Deployment Methods](#deployment-methods)
  - [Method 1: 1-Click Deployment via Cloud Build UI (Recommended)](#method-1-1-click-deployment-via-cloud-build-ui-recommended)
  - [Method 2: Fully Automated CI/CD with Git Triggers](#method-2-fully-automated-cicd-with-git-triggers)
  - [Method 3: Manual Deployment from Local Machine](#method-3-manual-deployment-from-local-machine)
- [Observability and Tracing](#observability-and-tracing)
- [Configuration](#configuration)

---

## Prerequisites

- **Google Cloud SDK**: Ensure `gcloud` is installed and you have authenticated by running `gcloud auth login`.
- **Python 3.10+**: With `venv` for managing virtual environments.
- **Permissions**: Your user account and the service accounts used for deployment and runtime require specific IAM roles. See the detailed setup sections for each deployment method.

---

## How It Works

The agent uses a combination of static instructions and dynamic, real-time context to understand user queries and interact with BigQuery.

1.  **Configuration (`agent_configs/`)**: Shell scripts define environment variables that point the agent to a specific BigQuery dataset, GCP project, Agentspace application, and other settings. For UI-based deployments, these are set using Cloud Build substitution variables.
2.  **Dynamic Prompt Construction (`instructions.py`, `instructions.yaml`)**: The agent is given a detailed set of instructions on how to behave. At startup, it dynamically fetches live context about the target data and injects it into a master prompt template.
3.  **Tool (`custom_tools.py`)**: The agent's primary tool is `execute_bigquery_query`, which allows it to run the SQL it generates against BigQuery.
4.  **Deployment (`deployment/`, `scripts/`, `cloudbuild.yaml`)**: The project supports multiple deployment methods, with the recommended approach being a reusable "1-click" trigger in the Cloud Build UI.

---

## Key Files and Directories

-   **`data_agent/`**: This is the core Python source code for the agent.
    -   `agent.py`: Contains the main `DataAgent` class that initializes the agent, loads tools, and processes instructions.
    -   `instructions.yaml`: The master prompt template. It defines the agent's persona, workflow, and rules for generating SQL.
    -   `instructions.py`: A helper module responsible for loading the `instructions.yaml` template and dynamically injecting live context (table schemas, data profiles) into it before passing it to the agent.
    -   `custom_tools.py`: Defines the custom tools available to the agent. The most important tool is `execute_bigquery_query`, which grants the agent the ability to run SQL against BigQuery.
    -   `utils.py`: A collection of utility functions that fetch the dynamic context from Google Cloud services like BigQuery and Dataplex.

-   **`agent_configs/`**: This directory holds the configuration files for different agent instances, primarily for local testing.
    -   `_config.sh` (e.g., `cem_config.sh`): These shell scripts define environment variables that control the agent's behavior, such as the target GCP project, BigQuery dataset, and display name. You can create new files here to configure agents for different datasets.

-   **`scripts/`**: This directory contains operational scripts for running, deploying, and managing the agent.
    -   `deploy.sh`: A comprehensive script for manually deploying the agent to Vertex AI Agent Engine and registering it with Agentspace.
    -   `run_local.sh`: Allows you to run the agent on your local machine for testing and debugging, using your local `gcloud` credentials.
    -   `agentspace_auth.sh`: A critical one-time script to set up the OAuth 2.0 configuration in Agentspace, enabling the agent to act on behalf of a user.

-   **`deployment/`**: Contains Python scripts used by the deployment process.
    -   `deploy_agentengine.py`: The underlying Python script called by `deploy.sh` to handle the API calls for creating and updating the agent in Vertex AI.

-   **`cloudbuild.yaml`**: The configuration file for Google Cloud Build. It defines the CI/CD pipeline for automated testing and deployment, providing a repeatable and secure way to deploy the agent. This file is central to the recommended UI-based deployment method.

---

## Scripts and Deployment Internals

This section details the purpose and execution flow of the key scripts responsible for testing, deploying, and managing the agent.

-   **`scripts/run_local.sh`**
    -   **Purpose**: To test the agent on your local machine without needing to deploy it to the cloud.
    -   **Execution Flow**: This script accepts a single argument: the path to a configuration file (e.g., `agent_configs/cem_config.sh`). It uses the `source` command to load the environment variables from that file and then executes `adk web` to start the ADK's local development server, which provides a web UI for chatting with your agent.

-   **`scripts/deploy.sh`**
    -   **Purpose**: To manually trigger a full deployment of the agent from your local machine. It acts as a user-friendly wrapper around the core Python deployment logic.
    -   **Execution Flow**: It requires a config file path and an action (`create`, `register`, or `delete`). The script first loads the environment variables from the config file. It then builds the agent's Python code into a wheel package (`.whl`). Finally, it calls the `deployment/deploy_agentengine.py` script, passing the action and any other arguments to it.

-   **`scripts/agentspace_auth.sh`**
    -   **Purpose**: A critical, one-time setup script to register the agent's OAuth 2.0 credentials with Agentspace. This is what enables the "act on behalf of user" functionality.
    -   **Execution Flow**: The script uses `curl` to send a `POST` request to the Google Discovery Engine API endpoint. It's idempotent; if the authorization configuration already exists (which results in a `409 ALREADY_EXISTS` error), it automatically retries with a `PATCH` request to update the existing configuration. This script is run automatically as part of the `cloudbuild.yaml` pipeline.

-   **`scripts/cloud_build_deploy.sh`**
    -   **Purpose**: A specialized version of `deploy.sh` designed to be run within the Google Cloud Build environment.
    -   **Execution Flow**: This script is very similar to `deploy.sh` but is tailored for the CI/CD environment. It sets the necessary `PATH` variables for the Cloud Build environment, builds the Python wheel, and then executes `deployment/deploy_agentengine.py`. It assumes all its configuration is provided by the Cloud Build trigger's substitution variables.

-   **`deployment/deploy_agentengine.py`**
    -   **Purpose**: This is the core deployment logic. This Python script makes the actual API calls to Google Cloud to create, register, and delete the agent.
    -   **Execution Flow**: It uses `argparse` to determine the action to perform (`create`, `register`, `delete`).
        -   **`create`**: It initializes the Vertex AI SDK, creates a Cloud Storage bucket for staging if needed, and then calls `vertexai.agent_engines.create()` to deploy the agent application. It passes the environment variables from the config/trigger to the agent engine.
        -   **`register`**: It takes the full resource name of an existing agent and uses the `requests` library to make a `POST` call to the Discovery Engine API, registering the agent with the specified Agentspace application.
        -   **`delete`**: It uses the Vertex AI SDK to find and delete the specified agent engine.

---

## Dynamic Prompt Construction
The agent's "brain" is the master prompt it receives at initialization. This prompt isn't static; it's built on-the-fly to provide the AI model with the freshest possible context about your data, which is key to its accuracy.

Here’s how the final prompt is assembled:
1.  **Static Template (`instructions.yaml`)**: Provides the skeleton of the prompt, including the core workflow and rules for generating SQL.
2.  **Live Data Fetching (`utils.py`)**: The script calls utility functions to fetch live context from Google Cloud:
    -   **Dataset, Table, and Column Descriptions**: Fetches rich, descriptive business context from BigQuery and Dataplex.
    -   **Data Profiles**: Queries a table to get statistical profiles of columns (e.g., top values, null percentages).
    -   **Few-Shot Examples**: Queries a table for curated question-and-SQL pairs to guide the model.
3.  **Prompt Assembly**: The fetched information is formatted and injected into the template, creating a comprehensive prompt.

---

## Data Preparation: The Key to Accuracy
The quality of the agent's responses is directly proportional to the quality of the metadata you provide.

-   **Critical**: Add rich, descriptive context to your BigQuery **Dataset, Table, and Column Descriptions**. This is the most important step.
-   **Recommended**: For higher accuracy, provide **Data Profiles** and **Few-Shot Examples** by creating and populating the corresponding BigQuery tables and pointing to them in your `_config.sh` file or Cloud Build variables.

---

## Enabling Authorization (OAuth 2.0)
To allow the agent to act on behalf of the end-user (e.g., querying BigQuery tables the user has access to but the agent's service account does not), you must configure OAuth 2.0. This is a prerequisite for any deployment that requires user-level permissions.

*The original guide for enabling auth in Agentspace can be found [here](https://drive.google.com/file/d/1BSbt_UUNdzy5YvEVuDez7RihMdJ6pbul/view?resourcekey=0-IYbPfqERhbtRzSu_gvHy6A).*

### Step 1: Create OAuth 2.0 Credentials (One-Time Setup)
1.  Navigate to the **[Credentials page](https://console.cloud.google.com/apis/credentials)** in the Google Cloud Console.
2.  Click **+ CREATE CREDENTIALS** and select **OAuth client ID**.
3.  For **Application type**, select **Web application**.
4.  Under **Authorized redirect URIs**, you **MUST** add `https://vertexaisearch.cloud.google.com/oauth-redirect`. This is the endpoint Agentspace uses to complete the OAuth flow.
    ![OAuth Client Configuration Screen](assets/oauth_client_config_screen.png)
5.  After creation, take note of the **Client ID** and **Client Secret**.
6.  Configure the **OAuth consent screen** and add the necessary scopes your agent needs to function.
    ![Scope Selection Screen](assets/scope_selection_screen.png)

### Step 2: Register Authorization with Agentspace via Script
Once you have your OAuth Client ID and Secret, you must register them with Agentspace. This project provides a powerful, idempotent script at `scripts/agentspace_auth.sh` to automate this one-time setup. The `cloudbuild.yaml` pipeline runs this for you automatically.

#### **What the Script Does**
The script communicates with the Discovery Engine API to create an "Authorization Resource". This resource securely stores your OAuth configuration and links it to a unique Authorization ID (`AUTH_ID`). This ID is later used by the agent deployment process to enable user-level permissions.

-   **Idempotent Logic**: The script is safe to run multiple times. It first tries to create the resource. If it receives a `409 ALREADY_EXISTS` error, it automatically switches to updating the existing resource with a `PATCH` request. This makes it ideal for CI/CD pipelines.
-   **Dynamic URI Construction**: It programmatically builds the full `OAUTH_AUTH_URI`, including all necessary parameters for a successful flow.
-   **Regional Endpoint Awareness**: It correctly targets the regional or global API endpoint based on the `AUTH_LOCATION` variable.

#### **How to Use the Script Manually**
This is typically run automatically by Cloud Build. However, to run it manually:
1.  **Open the Script**: Navigate to and open `scripts/agentspace_auth.sh`.
2.  **Edit the Configuration**: Fill in all the variables in the `--- CONFIGURATION ---` block.
3.  **Run the Script**: Execute from your terminal. A successful run will print a `200 OK` status.
    ```bash
    bash scripts/agentspace_auth.sh
    ```

### Step 3: Configure the Agent to Use Auth
Finally, ensure the agent's configuration points to the authorization you just registered. This is handled automatically by the Cloud Build substitution variables or the `_config.sh` files.

---

## Running the Agent Locally (for Testing)
This method is for quick testing and debugging on your local machine. It uses the ADK web server to provide an interface for interacting with your agent. It does not deploy the agent to the cloud.

1.  **Configure a Test Agent**:
    * Open a configuration file like `agent_configs/cem_config.sh`.
    * Fill in the environment variables with your GCP project details and the target BigQuery dataset you want to test against.

2.  **Create a Environment**:
    * Create and activate a virtual environment.
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```
    * Install dependencies.
    ```bash
    pip install -r requirements.txt
    ```
    * Create a .env file with the following variables.
    ```bash
    export GOOGLE_API_KEY=
    export GOOGLE_GENAI_USE_VERTEXAI=0
    ```
    
3.  **Run the Local Server**:
    * The `run_local.sh` script sources the variables from your chosen config file and starts the ADK web server.
    ```bash
    bash scripts/run_local.sh agent_configs/cem_config.sh
    ```
    * This will launch a web interface where you can chat with your agent and see its responses in real-time.

---

## Deployment Methods

### Method 1: 1-Click Deployment via Cloud Build UI (Recommended)
This method provides a powerful, reusable "1-click" deployment process directly from the Google Cloud Console. After an initial one-time setup of a Cloud Build trigger, you can deploy new, distinct instances of the Data Agent for different datasets simply by changing a few variables in the UI and clicking "Run".

This is the recommended approach for managing multiple data agents from a single codebase.

![](assets/cloud_build_ui.png)

#### **One-Time Setup**

1.  **Grant IAM Permissions**: Ensure the Cloud Build Service Account and the Agent Runtime Service Account have the necessary permissions as detailed in the **IAM Setup for Cloud Build** section below.

2.  **Store OAuth Secret**: Store your `OAUTH_CLIENT_SECRET` in Google Secret Manager with the name `OAUTH_CLIENT_SECRET`. The Cloud Build pipeline is configured to access this secret securely.

3.  **Connect Your Git Repository to Cloud Build**:
    * Navigate to the **[Cloud Build Triggers](https://console.cloud.google.com/cloud-build/triggers)** page in your GCP project.
    * Connect your Git provider (e.g., GitLab, GitHub, Bitbucket) as a source repository. For detailed instructions, see the official documentation (e.g., for [connecting a GitLab repository](https://cloud.google.com/build/docs/automating-builds/gitlab/build-repos-from-gitlab)).

4.  **Create the Cloud Build Trigger**:
    * Click **CREATE TRIGGER**.
    * Give it a name (e.g., `deploy-data-agent`).
    * Select the Git repository you just connected.
    * For **Configuration**, choose `Cloud Build configuration file (yaml or json)`.
    * Set the **Location** to your `cloudbuild.yaml` file within the repository.
    * Under **Advanced > Substitution variables**, you will see the variables defined in `cloudbuild.yaml` (e.g., `_DATASET_NAME`). You can set defaults, but the main goal is to override them at runtime.
    * Click **CREATE**.

#### **Deploying or Re-deploying an Agent**

With the trigger created, deploying a new agent is simple:

1.  Navigate to the **[Cloud Build Triggers](https://console.cloud.google.com/cloud-build/triggers)** page.
2.  Find your `deploy-data-agent` trigger and click **RUN**.
3.  A dialog box will appear, allowing you to override the default substitution variables.
4.  **Fill in the new agent's details**:
    * `_DATASET_NAME`: The name of the new BigQuery dataset to target.
    * `_DISPLAY_NAME`: The user-facing name for this new agent.
    * `_AGENT_DESCRIPTION`: A description for this new agent.
    * `_AGENTSPACE_ID`: The Agentspace application to register this agent with.
5.  Click **RUN TRIGGER**.

Cloud Build will now execute the pipeline defined in `cloudbuild.yaml`, using your specified variables to configure and deploy a new, distinct agent instance.

**Example**: To deploy a second agent for a `finance_data` dataset, you would simply run the same trigger again with `_DATASET_NAME` set to `finance_data`, `_DISPLAY_NAME` to `Finance Data Agent`, and so on. This allows you to maintain one central agent codebase while easily managing multiple specialized agent deployments.

---

### Method 2: Fully Automated CI/CD with Git Triggers
The CI/CD pipeline in `cloudbuild.yaml` can be configured to run automatically on every commit to a specific branch. This is ideal for a full CI/CD workflow where every change is tested and deployed.

-   **IAM for Cloud Build**: The Cloud Build service account needs extensive permissions, including the `Secret Manager Secret Accessor` role to access your OAuth secret.
    ```bash
    # Replace YOUR_PROJECT_ID and PROJECT_NUMBER
    gcloud projects add-iam-policy-binding YOUR_PROJECT_ID --member="serviceAccount:service-PROJECT_NUMBER@gcp-sa-cloudbuild.iam.gserviceaccount.com" --role="roles/aiplatform.admin"
    gcloud projects add-iam-policy-binding YOUR_PROJECT_ID --member="serviceAccount:service-PROJECT_NUMBER@gcp-sa-cloudbuild.iam.gserviceaccount.com" --role="roles/storage.admin"
    gcloud projects add-iam-policy-binding YOUR_PROJECT_ID --member="serviceAccount:service-PROJECT_NUMBER@gcp-sa-cloudbuild.iam.gserviceaccount.com" --role="roles/discoveryengine.admin"
    gcloud projects add-iam-policy-binding YOUR_PROJECT_ID --member="serviceAccount:service-PROJECT_NUMBER@gcp-sa-cloudbuild.iam.gserviceaccount.com" --role="roles/iam.serviceAccountUser"
    gcloud projects add-iam-policy-binding YOUR_PROJECT_ID --member="serviceAccount:service-PROJECT_NUMBER@gcp-sa-cloudbuild.iam.gserviceaccount.com" --role="roles/secretmanager.secretAccessor"
    ```
-   **IAM for Agent Runtime**: The agent's runtime service account (`service-PROJECT_NUMBER@gcp-sa-aiplatform-cc.iam.gserviceaccount.com`) needs permissions to query your data.
    ```bash
    # Permissions to query BigQuery and read Dataplex metadata
    gcloud projects add-iam-policy-binding YOUR_PROJECT_ID --member="serviceAccount:service-PROJECT_NUMBER@gcp-sa-aiplatform-cc.iam.gserviceaccount.com" --role="roles/bigquery.dataViewer"
    gcloud projects add-iam-policy-binding YOUR_PROJECT_ID --member="serviceAccount:service-PROJECT_NUMBER@gcp-sa-aiplatform-cc.iam.gserviceaccount.com" --role="roles/bigquery.jobUser"
    gcloud projects add-iam-policy-binding YOUR_PROJECT_ID --member="serviceAccount:service-PROJECT_NUMBER@gcp-sa-aiplatform-cc.iam.gserviceaccount.com" --role="roles/dataplex.metadataReader"
    ```
-   **To Deploy**: Simply configure your Cloud Build trigger to run on a push to a specific branch (e.g., `main`).

### Method 3: Manual Deployment from Local Machine
You can deploy directly from your local machine using the `deploy.sh` script.

#### **One-Time IAM Setup for Manual Deployment**
Your user account needs the following roles:
```bash
# Replace YOUR_PROJECT_ID and your-email@example.com
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID --member="user:your-email@example.com" --role="roles/discoveryengine.admin"
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID --member="user:your-email@example.com" --role="roles/iam.serviceAccountUser"
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID --member="user:your-email@example.com" --role="roles/aiplatform.admin"
```

#### **Manual Deployment Steps**
1.  **Set up Virtual Environment and Install Dependencies**.
2.  **Configure your Agent** in the `agent_configs/` directory.
3.  **Handle the OAuth Secret (IMPORTANT!)**: **Do not hardcode secrets.** Export it into your terminal session before you deploy:
    ```bash
    export OAUTH_CLIENT_SECRET="GOCSPX-..."
    ```
4.  **Run the Deployment Script**: The `deploy.sh` script handles all actions.
    -   Create & Register: `bash scripts/deploy.sh agent_configs/cem_config.sh create register`
    -   Create Only: `bash scripts/deploy.sh agent_configs/cem_config.sh create`
    -   Register an Existing Agent: `bash scripts/deploy.sh agent_configs/cem_config.sh register "projects/..."`
    -   Delete: `bash scripts/deploy.sh agent_configs/cem_config.sh delete "projects/..."`

---

## Observability and Tracing
To debug your agent and monitor its performance, you can enable Cloud Trace. This will export execution traces from the Agent Engine to Cloud Trace, allowing you to visualize the tool calls, LLM interactions, and latency for each request.

The full instructions for enabling and viewing traces can be found in the official Google Cloud documentation:
[Manage tracing for your agent](https://cloud.google.com/vertex-ai/generative-ai/docs/agent-engine/manage/tracing?_gl=1*1wnew2g*_ga*MjQ4OTIxMDc5LjE3NTI0ODYyMDU.*_ga_WH2QY8WWF5*czE3NTMwNjI5NTckbzYkZzEkdDE3NTMwNjMxOTQkajIzJGwwJGgw)

As part of the setup, ensure that tracing is enabled when the agent application is initialized within `deployment/deploy_agentengine.py`. This is done by setting the `enable_tracing` parameter to `True`:

```python
# In deployment/deploy_agentengine.py
adk_app = AdkApp(agent=root_agent, enable_tracing=True)
```

---

## Configuration
The agent's behavior is controlled by the `_config.sh` files (for local runs) or Cloud Build substitution variables (for cloud deployments).

-   **PROJECT_ID / PROJECT_NUMBER**: Your GCP Project identifiers.
-   **BQ_LOCATION / AE_LOCATION**: The regions for BigQuery and the Agent Engine.
-   **AUTH_LOCATION / AUTH_ID**: The location and ID for the OAuth configuration.
-   **OAUTH_CLIENT_ID / OAUTH_CLIENT_SECRET**: Your OAuth credentials.
-   **AGENTSPACE_ID**: The ID of the Agentspace application for registration.
-   **DATASET_NAME**: The BigQuery dataset to use.
-   **DATA_PROFILES_TABLE_FULL_ID**: Full ID of the table containing column statistics.
-   **FEW_SHOT_EXAMPLES_TABLE_FULL_ID**: Full ID of the table containing few-shot examples.
-   **DISPLAY_NAME**: The agent's user-facing name.
-   **AGENT_DESCRIPTION**: A brief description of the agent's purpose.