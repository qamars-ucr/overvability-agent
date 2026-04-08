# Travel Advisory Agent (Google ADK)

A travel advisory agent built with [Google Agent Development Kit (ADK)](https://google.github.io/adk-docs/) and deployed to **Vertex AI Agent Engine**. The agent provides weather, travel advisories, and currency exchange information for international destinations, with **Model Armor** guardrails for input/output safety and **OpenTelemetry** tracing for full observability.

## Architecture

```
User Query → Model Armor (input screening) → Gemini 2.0 Flash → Model Armor (output screening) → Response
                                                    │
                                          ┌─────────┼─────────┐
                                          ▼         ▼         ▼
                                     get_weather  get_travel  get_currency
                                                  _advisory   _rate
```

## What It Does

When a user asks about a travel destination, the agent calls three tools to provide a complete picture:

- **get_weather** — Current temperature, conditions, and humidity for a city
- **get_travel_advisory** — Safety level, summary, and tips for a country
- **get_currency_rate** — Exchange rate from USD to the destination's currency

Model Armor screens both the user's input and the model's output against safety filters (prompt injection, harassment, dangerous content, sensitive data, and malicious URLs) before anything reaches the user.

## Files

| File | Description |
|------|-------------|
| `agent.py` | Defines the root agent with tools and Model Armor callbacks |
| `tools.py` | Three tool functions (weather, travel advisory, currency) |
| `model_armor_guard.py` | Model Armor integration — screens input/output via `before_model_callback` and `after_model_callback` |
| `deploy.py` | Deploys the agent to Vertex AI Agent Engine with tracing enabled |
| `test_adk_app_agent.py` | Test script for the deployed agent |

## Prerequisites

- **Google Cloud project** with billing enabled
- **APIs enabled:**
  - Vertex AI API
  - Model Armor API (`modelarmor.googleapis.com`)
  - Cloud Logging API
  - Telemetry (OTLP) API
- **Model Armor template** created (see [model-armor/README.md](../model-armor/README.md))
- **GCS staging bucket** for deployment artifacts
- **Python 3.11+**
- **Authentication:** `gcloud auth application-default login`

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/gps-ce-aiml/observability-agent.git
cd observability-agent/travel_agent_adk
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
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

This deploys the agent with `enable_tracing=True` for full observability. After deployment, the script outputs the `AGENT_ENGINE_RESOURCE_NAME` — add it to your `.env` file.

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
| `STAGING_BUCKET` | GCS bucket for deployment artifacts |
| `AGENT_ENGINE_RESOURCE_NAME` | Resource name of the deployed agent (set after deployment) |

## Observability

With `enable_tracing=True` and telemetry enabled, you get:

- **Models tab** — LLM call latency, token usage, and full prompt/response content
- **Tools tab** — Tool invocation traces, input/output, and error rates
- **Cloud Logging** — Model Armor filter decisions (`[ModelArmorGuard] BLOCKED/PASSED`)

After deploying, allow ~3 minutes for traces to appear in the Vertex AI Agent Engine dashboard.