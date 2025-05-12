# Data Agent

This project is a data agent application with a React frontend and a Python backend. The agent leverages custom tools to interact with data and provide insights.

## How it Works

This project is designed to provide a user interface for interacting with a data agent. The backend (`backend/app.py`) dynamically determines the location of the React frontend build files based on the environment.

*   **Frontend:** Developed with React and Vite, the frontend provides a user interface for interacting with the data agent. It features components for chat interface, data preview, horizontal and vertical navigation, and solution architecture. The frontend communicates with the backend through API calls. Key components include `App.js` for the main application and various components in the `frontend/src/components` directory.
*   **Backend:** The backend is a Python application that serves as the data agent. It exposes API endpoints that the frontend interacts with. The backend's primary function is to process user requests, interact with data sources, and provide responses. The agent logic is implemented in `data_agent/agent.py`.
*   **Agentic Architecture:** The core intelligence resides in the agent implemented in `data_agent/agent.py`. This agent is designed to understand natural language queries from the user and determine the appropriate actions to take. The agent is equipped with a set of custom tools defined in `data_agent/custom_tools.py`.
*   **Tools and Function Calling:** The agent's capabilities are extended through the use of custom tools (implemented as Python functions in `data_agent/custom_tools.py`). These tools simulate interactions with various external systems or data sources. Examples of implemented tools include:
    *   (Add specific tool descriptions here based on `data_agent/custom_tools.py`)
    This architecture demonstrates how agents can be augmented with external capabilities to create more powerful and useful applications.



## Minimal Local Setup

For a quick start and testing the core agent functionality with a minimalistic UI, follow these steps:

1.  **Install Python Dependencies:**
    *   Ensure you have Python installed (Specify required version, e.g., 3.9+).
    *   Create and activate a virtual environment (optional but recommended):
        ```bash
        python3 -m venv venv
        source venv/bin/activate  # On Linux/macOS
        # venv\Scripts\activate  # On Windows
        ```
    *   Install the required Python packages, including the `google-adk`:
        ```bash
        pip install -r requirements.txt
        ```
2.  **Run the ADK Web UI:**
    *   With the virtual environment activated (if used), run the following command from the project root directory:
        ```bash
        adk web
        ```
    *   This will start a minimalistic web interface provided by the `google-adk` for interacting with the agent. Open the provided URL in your web browser.

1.  **Install Python Dependencies:**
    *   Ensure you have Python installed (Specify required version, e.g., 3.9+).
    *   Create and activate a virtual environment (optional but recommended):
        ```bash
        python3 -m venv venv
        source venv/bin/activate  # On Linux/macOS
        # venv\Scripts\activate  # On Windows
        ```
    *   Install the required Python packages, including the `google-adk`:
        ```bash
        pip install -r requirements.txt
        ```
2.  **Run the ADK Web UI:**
    *   With the virtual environment activated (if used), run the following command from the project root directory:
        ```bash
        adk web
        ```
    *   This will start a minimalistic web interface provided by the `google-adk` for interacting with the agent. Open the provided URL in your web browser.

## Full-stack Local Setup

To run the complete application with the React frontend and Python backend, follow these steps:

### Prerequisites

Before you begin, ensure you have the following installed:

*   **Python:** (Specify required version, e.g., 3.9+)
*   **Node.js & npm:** (Specify required version, e.g., 16+)
*   **Git:** For cloning the repository.
*   **Google Cloud SDK:** Ensure `gcloud` is installed and authenticated (`gcloud auth login`).
*   **Permissions:** Your authenticated user or service account needs permissions to use Cloud Build, Artifact Registry, and Cloud Run within your GCP project.
*   **APIs Enabled:** Ensure the Cloud Build API, Artifact Registry API, and Cloud Run Admin API are enabled in your GCP project.
*   **Artifact Registry Repository:** Ensure the Artifact Registry repository specified in `scripts/deploy.sh` (default: `telco-da-repo` in `us-central1`) exists in your project.

### Project Setup

1.  **Clone the Repository:**
    ```bash
    git clone <your-repository-url>
    cd data-agent
    ```
2.  **Backend Setup (Python):**
    *   **Create and Activate Virtual Environment:**
        ```bash
        python3 -m venv venv
        source venv/bin/activate  # On Linux/macOS
        # venv\Scripts\activate  # On Windows
        ```
    *   **Install Python Dependencies:**
        ```bash
        pip install -r requirements.txt
        ```
3.  **Frontend Setup (React):**
    *   **Navigate to Frontend Directory:**
        ```bash
        cd frontend
        ```
    *   **Install Node.js Dependencies:**
        ```bash
        npm install
        ```
    *   **Navigate Back to Root:**
        ```bash
        cd ..
        ```

### Running the Application

You need to run the backend and frontend servers simultaneously.

1.  **Run the Backend Server:**
    *   Open a terminal window in the project root directory.
    *   Activate the virtual environment:
        ```bash
        source venv/bin/activate
        ```
    *   Start the Python server:
        ```bash
        python backend/app.py
        ```
    *   The backend should now be running, typically on `http://localhost:5000`. Keep this terminal open.
2.  **Run the Frontend Server:**
    *   Open a *new* terminal window in the project root directory.
    *   Start the Vite development server:
        ```bash
        cd frontend
        npm run dev
        ```
    *   The frontend should now be running, typically on `http://localhost:5173`.
    *   Open the frontend URL in your web browser to use the application.

## Deploy

The project is configured for deployment to Google Cloud Run using Docker and Cloud Build.

### How Deployment Works

The deployment process is orchestrated by the `scripts/deploy.sh` script. This script performs the following key steps:

1.  **Configuration:** Reads project-specific variables, including the Google Cloud Project ID, from `scripts/init.sh`.
2.  **Build Trigger:** Submits a build request to Google Cloud Build using the `cloudbuild.yaml` configuration file.
3.  **Docker Image Build:** Cloud Build uses the `Dockerfile` to build a container image. The `Dockerfile` defines the environment and dependencies for the application, including building the React frontend and setting up the Python backend.
4.  **Image Push:** Upon successful build, Cloud Build pushes the resulting Docker image to Google Artifact Registry.
5.  **Cloud Run Deployment:** The `scripts/deploy.sh` script then deploys the newly built image from Artifact Registry to the specified Google Cloud Run service.

### Prerequisites

Before deploying, ensure you have the following:

1.  **Google Cloud SDK:** Ensure `gcloud` is installed and authenticated (`gcloud auth login`).
2.  **Required APIs Enabled:** Ensure the following APIs are enabled in your GCP project:
    *   Cloud Build API
    *   Artifact Registry API
    *   Cloud Run Admin API
3.  **Required IAM Permissions:** Your authenticated user or service account needs permissions to:
    *   Submit builds to Cloud Build.
    *   Push and pull images from Artifact Registry.
    *   Deploy services to Cloud Run.
    *   A common approach is to grant roles like `Cloud Build Editor`, `Artifact Registry Administrator`, and `Cloud Run Developer` or more granular permissions as per your organization's security policies.
4.  **Artifact Registry Repository:** Ensure the Artifact Registry repository specified in `scripts/deploy.sh` (default: `telco-da-repo` in `us-central1`) exists in your project. Create it if it doesn't:
    ```bash
    gcloud artifacts repositories create telco-da-repo \
        --repository-format=docker \
        --location=us-central1 \
        --description="Docker repository for Data Agent"
    ```

### Using the Deployment Script (`scripts/deploy.sh`)

This script automates the process of building the Docker image using Cloud Build and deploying it to the appropriate Cloud Run service.

**Steps:**

1.  **Configure Project ID:**
    *   Edit the `scripts/init.sh` file.
    *   Set the `PROJECT_ID` variable to your actual Google Cloud Project ID.
        ```bash
        # scripts/init.sh
        # Your project name. It acts as a unique identifier.
        export PROJECT_NAME=cymbal-telco-da # Optional, can be changed
        # Your GCP Project ID
        export PROJECT_ID=your-gcp-project-id-here # <-- UPDATE THIS LINE
        ```

2.  **Run the Deployment Script:**
    *   Navigate to the project root directory (`data-agent`).
    *   Make the script executable (if needed): `chmod +x scripts/deploy.sh`
    *   Execute the script, providing either `app` (for the Flask backend) as an argument:
        ```bash
        # To deploy the Flask backend service:
        ./scripts/deploy.sh app
        ```
    * The script will:
        *   Source the `PROJECT_ID` from `init.sh`.
        *   Submit a build to Google Cloud Build using `cloudbuild.yaml`.
        *   Deploy the built image from Artifact Registry to the corresponding Cloud Run service (`telco-da-app`).
        *   Output the URL of the deployed service upon success.

You will need appropriate GCP permissions and configuration (Project ID, Artifact Registry).

## Project Structure

```
.
├── .dockerignore      # Files ignored by Docker build
├── .gcloudignore      # Files ignored by gcloud commands
├── .gitignore         # Files ignored by Git
├── backend/           # Python backend code
│   ├── app.py           # Main application file
│   ├── utils.py         # Utility functions
│   └── __init__.py
├── data_agent/        # Agent related code
│   ├── agent.py         # Agent implementation
│   ├── constants.py     # Constants
│   ├── custom_tools.py  # Custom tools for the agent
│   ├── instructions.py  # Instructions for the agent
│   └── __init__.py
├── frontend/          # React frontend application
│   ├── public/          # Static assets
│   ├── src/             # Source code
│   │   ├── App.css        # Main application CSS
│   │   ├── App.js         # Main application component
│   │   ├── components/    # React components
│   │   ├── index.css      # Index CSS
│   │   ├── index.js       # Index JS
│   │   └── reportWebVitals.js # Web vitals reporting
│   ├── package.json     # Node.js dependencies and scripts
│   └── vite.config.js   # Vite configuration
├── scripts/           # Scripts
│   ├── deploy.sh      # Deployment script
│   └── init.sh        # Initialization script
├── Dockerfile         # Docker configuration
├── entrypoint.sh      # Entrypoint script
├── README.md          # This file
└── requirements.txt   # Python dependencies
```


The Flask backend dynamically determines the location of the React frontend build files based on the environment:

*   **Docker:** Inside a Docker container, the backend expects the build files to be located at `/app/frontend_build`. This is because the `Dockerfile` copies the built frontend files to this location.
*   **Local Development:** When running locally, the backend expects the build files to be located in the `frontend/dist` directory within the project.

This logic is implemented in the `create_app` function within `backend/app.py`.

```python
    react_build_dir_config = None # Initialize config variable
    if app_env == 'docker':
        # Inside Docker, use the absolute path where Dockerfile copies the build files
        react_build_path = '/app/frontend_build'
        print(f"Docker mode: Determined build directory as: {react_build_path}")
    else:
        # Locally, point to the actual build output directory in the source tree
        react_build_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'frontend', 'dist'))
        print(f"Local mode: Determined build directory as: {react_build_path}")
