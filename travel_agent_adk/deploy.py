"""
Deploy Travel Advisory Agent to Vertex AI Agent Engine (AdkApp)

This script deploys the agent using AdkApp with:
- enable_tracing=True for full observability dashboard support
- Model Armor guardrails (via the agent's before/after callbacks)
- OpenTelemetry telemetry for Models/Tools dashboard tabs

Prerequisites:
- google-cloud-aiplatform >= v1.126.1
- google-adk >= v1.18.0
- Telemetry (OTLP) API enabled in your GCP project
- Cloud Logging API enabled in your GCP project

Usage:
    python deploy.py
"""

import os

import vertexai
from dotenv import load_dotenv
from vertexai import agent_engines
from vertexai.agent_engines import AdkApp

load_dotenv()

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT")
LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION")
STAGING_BUCKET = os.getenv("STAGING_BUCKET")

vertexai.init(
    project=PROJECT_ID,
    staging_bucket=STAGING_BUCKET,
)

from agent import root_agent

app = AdkApp(
    agent=root_agent,
    enable_tracing=True,
)

remote_app = agent_engines.create(
    agent_engine=app,
    display_name="travel-agent-adk",
    requirements=[
        "google-cloud-aiplatform[agent_engines,adk]>=1.126.1",
        "google-adk==1.25.1",  # Pin exact version
        "google-cloud-modelarmor",
        "google-cloud-logging",
        "opentelemetry-instrumentation-google-genai>=0.4b0",
    ],
    extra_packages=[
        "./agent.py",
        "./tools.py",
        "./model_armor_guard.py",
    ],
    env_vars={
        "GOOGLE_GENAI_USE_VERTEXAI": os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "1"),
        "GOOGLE_CLOUD_LOCATION": LOCATION,
        "GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY": os.getenv(
            "GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY", "true"
        ),
        "OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT": os.getenv(
            "OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT", "true"
        ),
        "MODEL_ARMOR_LOCATION": os.getenv("MODEL_ARMOR_LOCATION", LOCATION),
        "MODEL_ARMOR_PROJECT": os.getenv("MODEL_ARMOR_PROJECT", PROJECT_ID),
        "TEMPLATE_NAME": os.getenv("TEMPLATE_NAME")
    },
)

resource_name = remote_app.gca_resource.name
resource_id = resource_name.rsplit("/", 1)[-1]

print(f"Deployed AdkApp agent: {resource_name}")
print(f"Resource ID: {resource_id}")
print()
print("Update your .env:")
print(f"  AGENT_ENGINE_RESOURCE_NAME=projects/{PROJECT_ID}/locations/{LOCATION}/reasoningEngines/{resource_id}")
print()
print("Send a test query and check the Models/Tools dashboard tabs after ~3 min.")
