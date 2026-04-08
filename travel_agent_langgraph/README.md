# Travel Advisory Agent (LangGraph)

A travel advisory agent built with [LangGraph](https://langchain-ai.github.io/langgraph/) and deployed to **Vertex AI Agent Engine** via a thin ADK wrapper. The core agent logic is pure LangGraph + LangChain — the ADK shell exists only to provide the streaming interface that Vertex AI Agent Engine requires.

This agent provides weather, travel advisories, and currency exchange information, with **Model Armor** guardrails and **OpenTelemetry** tracing for full observability.

## Architecture

```
Vertex AI Agent Engine
  └── ADK Shell (agent.py) ─── before/after Model Armor callbacks
        └── travel_assistant tool
              └── LangGraph (travel_graph.py)
                    ├── Model Armor screen_input()
                    ├── StateGraph
                    │     ├── agent_node (Gemini 2.5 Flash + tools)
                    │     └── tool_node
                    │           ├── weather_tool
                    │           ├── advisory_tool
                    │           └── currency_tool
                    └── Model Armor screen_output()
```

The agent has **two layers** of Model Armor protection:
1. **ADK level** — `before_model_callback` / `after_model_callback` on the outer ADK agent
2. **LangGraph level** — `screen_input()` / `screen_output()` inside the graph execution

## What It Does

When a user asks about a travel destination, the LangGraph agent calls three tools:

- **weather_tool** — Current temperature, conditions, and humidity for a city
- **advisory_tool** — Safety level, summary, and tips for a country
- **currency_tool** — Exchange rate from USD to the destination's currency

## Files

| File | Description |
|------|-------------|
| `agent.py` | Thin ADK wrapper — routes all queries to the LangGraph via `travel_assistant` tool |
| `travel_graph.py` | Core agent logic — pure LangGraph StateGraph with Model Armor screening |
| `tools.py` | Three tool functions (weather, travel advisory, currency) |
| `model_armor_guard.py` | Model Armor integration — supports both LangGraph (`screen_input`/`screen_output`) and ADK (`before_model_callback`/`after_model_callback`) patterns |
| `deploy.py` | Deploys the agent to Vertex AI Agent Engine with tracing enabled |
| `requirements.txt` | Python dependencies |
| `test.py` | Test script for the deployed agent |
| `test_local.py` | Test script for running locally |

## Why the ADK Wrapper?

Vertex AI Agent Engine requires the `streaming_agent_run_with_events` method that ADK provides. Rather than rewriting the agent in ADK, we keep the LangGraph logic clean and separate (`travel_graph.py` has zero ADK dependencies) and wrap it with a minimal ADK agent that delegates everything through a single tool call.

## Prerequisites

- **Google Cloud project** with billing enabled
- **APIs enabled:**
  - Vertex AI API
  - Model Armor API (`modelarmor.googleapis.com`)
  - Cloud Logging API
  - Telemetry (OTLP) API
- **Model Armor template** created (see [model-armor/README.md](../model-armor/README.md))
- **Python 3.11+**
- **Authentication:** `gcloud auth application-default login`

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/gps-ce-aiml/observability-agent.git
cd observability-agent/travel_agent_langgraph
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

`requirements.txt` contains:
```
google-cloud-aiplatform[agent_engines,langchain]
langgraph
langchain-google-vertexai
google-cloud-modelarmor
```

### 3. Create your `.env` file

Using the `.env.example` file in the root directory, create a `.env` file in this folder with those environment variables.

### 4. Create the Model Armor template (if you haven't already)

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

See [model-armor/README.md](../model-armor/README.md) for full details on the template configuration.

### 5. Lint the code

We use [Ruff](https://github.com/astral-sh/ruff) for fast linting and formatting.

```bash
# Run from the repository root
ruff check .
```

### 6. Test locally

You can run the agent locally to verify tool calls and Model Armor safety guardrails:

```bash
python test_local.py
```

### 7. Deploy to Vertex AI Agent Engine

```bash
python deploy.py
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `GOOGLE_GENAI_USE_VERTEXAI` | Set to `1` to use Vertex AI as the Gemini backend |
| `GOOGLE_CLOUD_PROJECT` | Your GCP project ID |
| `GOOGLE_CLOUD_LOCATION` | GCP region (e.g., `us-central1`) |
| `GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY` | Enables OpenTelemetry telemetry for the Agent Engine |
| `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT` | Captures full message content in traces |
| `TEMPLATE_NAME` | Name of your Model Armor template |
| `MODEL_ARMOR_LOCATION` | Region where the Model Armor template lives |
| `MODEL_ARMOR_PROJECT` | Project where the Model Armor template lives |

## Key Difference from the ADK Version

| | `travel_agent_adk` | `travel_agent_langgraph` |
|---|---|---|
| **Core framework** | Google ADK natively | LangGraph + LangChain |
| **LLM** | Gemini 2.0 Flash | Gemini 2.5 Flash |
| **Model Armor integration** | ADK callbacks only | Dual — LangGraph `screen_input`/`screen_output` + ADK callbacks |
| **Tool definition** | Plain Python functions | LangChain `@tool` decorated functions |
| **Graph** | Implicit (ADK manages) | Explicit `StateGraph` with nodes and edges |
| **ADK dependency** | Full | Wrapper only (zero ADK imports in `travel_graph.py`) |

## Observability

With telemetry enabled, you get:

- **Models tab** — LLM call latency, token usage, and full prompt/response content
- **Tools tab** — Tool invocation traces, input/output, and error rates
- **Cloud Logging** — Model Armor filter decisions (`[ModelArmorGuard] BLOCKED/PASSED`)

After deploying, allow ~3 minutes for traces to appear in the Vertex AI Agent Engine dashboard.