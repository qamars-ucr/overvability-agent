"""Deploy ADK-wrapped Travel Agent to Vertex AI Agent Engine."""

import os

import vertexai
from dotenv import load_dotenv
from google.cloud.aiplatform import initializer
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

print(f"[DEBUG] After vertexai.init: location = {initializer.global_config.location}")

from agent import root_agent

print(f"[DEBUG] After import root_agent: location = {initializer.global_config.location}")

print("DEPLOYING TO AGENT ENGINE")

# Create AdkApp first (this clobbers location)
adk_app = AdkApp(
    agent=root_agent,
    enable_tracing=True,
)

print(f"[DEBUG] After AdkApp(): location = {initializer.global_config.location}")

# Aggressive reset: full re-init
vertexai.init(project=PROJECT_ID, staging_bucket=STAGING_BUCKET)
#initializer.global_config._location = LOCATION

print(f"[DEBUG] After reset: location = {initializer.global_config.location}")
print(f"[DEBUG] common_location_path = {initializer.global_config.common_location_path()}")

remote_agent = agent_engines.create(
    adk_app,
    display_name="travel-agent-langgraph",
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
    requirements=[
        "google-cloud-aiplatform[agent_engines,adk]",
        "google-adk==1.25.1",
        "langgraph",
        "langchain-google-vertexai",
        "google-cloud-modelarmor",
        "google-cloud-logging",
        "opentelemetry-instrumentation-google-genai",
        "opentelemetry-instrumentation-httpx",
        "opentelemetry-instrumentation-grpc",
        "opentelemetry-instrumentation-fastapi",
        "openinference-instrumentation-langchain",
        "python-dotenv"
    ],
    extra_packages=[
        "./agent.py",
        "./travel_graph.py",
        "./tools.py",
        "./model_armor_guard.py",
    ],
)

resource_name = remote_agent.resource_name
resource_id = resource_name.rsplit("/", 1)[-1]

print(f"Resource name: {resource_name}")
print(f"Resource ID:   {resource_id}")
print("\nConsole URL:")
print(
    f"  https://console.cloud.google.com/vertex-ai/agent-engine/"
    f"{resource_id}?project={PROJECT_ID}"
)
print(f"\n  Update your Gemini Enterprise agent to use reasoning engine ID: {resource_id}")
