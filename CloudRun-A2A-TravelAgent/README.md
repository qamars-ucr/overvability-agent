# Travel Advisory Agent (Cloud Run + A2A Protocol)

A travel advisory agent deployed to **Cloud Run** using the [Agent-to-Agent (A2A) protocol](https://github.com/google/A2A). This agent exposes a standard A2A HTTP endpoint that **Gemini Enterprise** (or any A2A-compatible client) can call directly. It uses the same travel tools and **Model Armor** guardrails as the other agent variants.

## Architecture

```
Gemini Enterprise / A2A Client
  └── HTTPS (A2A Protocol)
        └── Cloud Run (server.py - Starlette)
              └── A2A Request Handler
                    └── TravelAgentExecutor (agent_executor.py)
                          └── ADK Runner
                                └── ADK Agent (agent.py)
                                      ├── Model Armor (before/after callbacks)
                                      └── Tools
                                            ├── get_weather
                                            ├── get_travel_advisory
                                            └── get_currency_rate
```

The A2A agent card is served at `/.well-known/agent.json`, which Gemini Enterprise reads to discover the agent's capabilities and skills.

## What It Does

Exposes the travel advisory agent as an A2A-compliant HTTP service. When Gemini Enterprise (or any A2A client) sends a request, the agent:

1. Receives the query via the A2A protocol
2. Screens input through Model Armor
3. Runs the ADK agent with three tools (weather, travel advisory, currency)
4. Screens output through Model Armor
5. Returns the response as an A2A task artifact

## Files

| File | Description |
|------|-------------|
| `server.py` | A2A HTTP server — Starlette app served by Uvicorn on Cloud Run |
| `agent_card.py` | A2A agent card — defines skills, capabilities, and the service URL |
| `agent_executor.py` | A2A executor — bridges the A2A protocol to the ADK Runner |
| `agent.py` | ADK agent definition with Model Armor callbacks |
| `tools.py` | Three tool functions (weather, travel advisory, currency) |
| `model_armor_guard.py` | Model Armor integration for input/output screening |
| `deploy.sh` | End-to-end deployment script (Cloud Run deploy, IAM, agent card verification) |
| `Dockerfile` | Container image for Cloud Run |
| `requirements.txt` | Python dependencies |

## Prerequisites

- **Google Cloud project** with billing enabled
- **APIs enabled:**
  - Cloud Run API
  - Vertex AI API
  - Model Armor API (`modelarmor.googleapis.com`)
- **Model Armor template** created (see [model-armor/README.md](../model-armor/README.md))
- **Python 3.11+**
- **Docker** (Cloud Run builds from source using Cloud Build)
- **Authentication:** `gcloud auth login`

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/gps-ce-aiml/observability-agent.git
cd observability-agent/CloudRun-A2A-TravelAgent
```

### 2. Create the Model Armor template (if you haven't already)

```bash
gcloud model-armor templates create travel-agent-safety \
  --location=us-central1 \
  --project=YOUR_PROJECT_ID \
  --rai-settings-filters='[
    {"filterType":"HATE_SPEECH","confidenceLevel":"MEDIUM_AND_ABOVE"},
    {"filterType":"HARASSMENT","confidenceLevel":"MEDIUM_AND_ABOVE"},
    {"filterType":"SEXUALLY_EXPLICIT","confidenceLevel":"MEDIUM_AND_ABOVE"},
    {"filterType":"DANGEROUS","confidenceLevel":"MEDIUM_AND_ABOVE"}
  ]' \
  --basic-config-filter-enforcement=enabled \
  --pi-and-jailbreak-filter-settings-enforcement=enabled \
  --pi-and-jailbreak-filter-settings-confidence-level=LOW_AND_ABOVE \
  --malicious-uri-filter-settings-enforcement=enabled \
  --template-metadata-log-operations \
  --template-metadata-log-sanitize-operations
```

See [model-armor/README.md](../model-armor/README.md) for full details.

### 3. Create your `.env` file

Using the `.env.example` file in the root directory, create a `.env` file in this folder with those environment variables.

### 4. Deploy to Cloud Run

The `deploy.sh` script handles the full deployment workflow:

```bash
bash deploy.sh
```

What it does:
1. Deploys the container to Cloud Run (builds from source)
2. Retrieves the service URL
3. Updates the `A2A_AGENT_URL` environment variable with the real URL
4. Grants IAM invoker access to your domain and the Gemini Enterprise service account
5. Verifies the agent card at `/.well-known/agent.json`
6. Prints the agent card JSON for registering in Gemini Enterprise

Before running, update these variables in `deploy.sh` to match your project:

```bash
PROJECT_ID="your-project-id"
REGION="us-central1"
SERVICE_NAME="travel-agent-a2a"
```

### 5. Register in Gemini Enterprise

After deployment, the script outputs the agent card JSON. To register:

1. Go to **Gemini Enterprise** > your app > **Agents** > **Add**
2. Select **Custom agent via A2A**
3. Paste the agent card JSON from the deploy script output
4. Configure with identity token authentication

### 6. Test locally (optional)

```bash
pip install -r requirements.txt
python server.py
```

The server starts on `http://localhost:8080`. Test the agent card:

```bash
curl http://localhost:8080/.well-known/agent.json | python3 -m json.tool
```

## Environment Variables

These are set automatically by `deploy.sh`:

| Variable | Description |
|----------|-------------|
| `GOOGLE_CLOUD_PROJECT` | Your GCP project ID |
| `GOOGLE_CLOUD_LOCATION` | GCP region (e.g., `us-central1`) |
| `GOOGLE_GENAI_USE_VERTEXAI` | Set to `1` to use Vertex AI as the Gemini backend |
| `MODEL_ARMOR_PROJECT` | Project where the Model Armor template lives |
| `MODEL_ARMOR_LOCATION` | Region where the Model Armor template lives |
| `TEMPLATE_NAME` | Name of your Model Armor template |
| `A2A_AGENT_URL` | The Cloud Run service URL (set after deploy) |
| `PORT` | Server port (defaults to `8080`, set by Cloud Run) |

## A2A Agent Card

The agent advertises three skills via the A2A protocol:

| Skill | Description | Example Query |
|-------|-------------|---------------|
| `get_weather` | Current weather conditions | "What is the weather like in Tokyo?" |
| `get_travel_advisory` | Safety and travel advisories | "Is it safe to travel to Egypt?" |
| `get_currency_rate` | Currency exchange rates | "What is the exchange rate from USD to EUR?" |

## Key Differences from Other Variants

| | `travel_agent_adk` | `travel_agent_langgraph` | `CloudRun-A2A-TravelAgent` |
|---|---|---|---|
| **Deployment** | Vertex AI Agent Engine | Vertex AI Agent Engine | Cloud Run |
| **Protocol** | Agent Engine API | Agent Engine API | A2A (HTTP) |
| **Client** | Agent Engine SDK | Agent Engine SDK | Gemini Enterprise / any A2A client |
| **Server** | Managed | Managed | Starlette + Uvicorn |
| **Session management** | Agent Engine | Agent Engine | In-memory (per container) |
| **IAM** | Agent Engine handles | Agent Engine handles | Cloud Run IAM + deploy script |
