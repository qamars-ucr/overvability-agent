#!/bin/bash
# Deploy Travel Advisory A2A Agent to Cloud Run
#
# Usage: bash deploy.sh
#
# This script:
# 1. Deploys to Cloud Run
# 2. Gets the service URL
# 3. Updates the A2A_AGENT_URL env var so the agent card reflects the real URL
# 4. Sets IAM policy for domain and Gemini Enterprise service account
# 5. Prints the agent card JSON for registering in Gemini Enterprise

set -e

# Load environment variables from .env file safely
if [ -f .env ]; then
    echo "Loading environment variables from .env"
    set -a
    source .env
    set +a
elif [ -f ../.env ]; then
    echo "Loading environment variables from ../.env"
    set -a
    source ../.env
    set +a
fi

# Configuration
PROJECT_ID=${GOOGLE_CLOUD_PROJECT}
REGION=${GOOGLE_CLOUD_LOCATION:-"us-central1"}
SERVICE_NAME=${SERVICE_NAME:-"travel-agent-a2a"}
TEMPLATE_NAME=${TEMPLATE_NAME:-"travel-agent-safety"}
GOOGLE_GENAI_USE_VERTEXAI=${GOOGLE_GENAI_USE_VERTEXAI:-1}
MODEL_ARMOR_PROJECT=${MODEL_ARMOR_PROJECT:-$PROJECT_ID}
MODEL_ARMOR_LOCATION=${MODEL_ARMOR_LOCATION:-$REGION}

# Validation of critical variables
if [ -z "$PROJECT_ID" ]; then
    echo "Error: GOOGLE_CLOUD_PROJECT is not set. Please set it in .env or as an environment variable."
    exit 1
fi

if [ -z "$TEMPLATE_NAME" ]; then
    echo "Error: TEMPLATE_NAME is not set. Please set it in .env or as an environment variable."
    exit 1
fi

if [ -z "$MODEL_ARMOR_PROJECT" ]; then
    echo "Error: MODEL_ARMOR_PROJECT is not set. Please set it in .env or as an environment variable."
    exit 1
fi

if [ -z "$MODEL_ARMOR_LOCATION" ]; then
    echo "Error: MODEL_ARMOR_LOCATION is not set. Please set it in .env or as an environment variable."
    exit 1
fi

# Dynamically resolve project number and domain
PROJECT_NUMBER=$(gcloud projects describe $PROJECT_ID --format="value(projectNumber)")
ACCOUNT=$(gcloud config get-value account)
DOMAIN=$(echo $ACCOUNT | cut -d'@' -f2)

echo "Project ID: $PROJECT_ID"
echo "Project Number: $PROJECT_NUMBER"
echo "Domain: $DOMAIN"

echo ""
echo "=== Step 1: Deploy to Cloud Run ==="
gcloud run deploy $SERVICE_NAME \
  --source . \
  --region $REGION \
  --project $PROJECT_ID \
  --no-allow-unauthenticated \
  --set-env-vars="GOOGLE_CLOUD_PROJECT=$PROJECT_ID,GOOGLE_CLOUD_LOCATION=$REGION,GOOGLE_GENAI_USE_VERTEXAI=$GOOGLE_GENAI_USE_VERTEXAI,MODEL_ARMOR_PROJECT=$MODEL_ARMOR_PROJECT,MODEL_ARMOR_LOCATION=$MODEL_ARMOR_LOCATION,TEMPLATE_NAME=$TEMPLATE_NAME,A2A_AGENT_URL=https://placeholder"

echo ""
echo "=== Step 2: Get service URL ==="
SERVICE_URL=$(gcloud run services describe $SERVICE_NAME \
  --region $REGION \
  --project $PROJECT_ID \
  --format="value(status.url)")
echo "Service URL: $SERVICE_URL"

echo ""
echo "=== Step 3: Update A2A_AGENT_URL env var ==="
gcloud run services update $SERVICE_NAME \
  --region $REGION \
  --project $PROJECT_ID \
  --update-env-vars="A2A_AGENT_URL=$SERVICE_URL"

echo ""
echo "=== Step 4: Set IAM policy ==="
echo "Granting domain access: $DOMAIN"
gcloud beta run services add-iam-policy-binding $SERVICE_NAME \
  --region $REGION \
  --project $PROJECT_ID \
  --member=domain:$DOMAIN \
  --role=roles/run.invoker

echo "Granting Gemini Enterprise access: service-$PROJECT_NUMBER@gcp-sa-discoveryengine.iam.gserviceaccount.com"
gcloud beta run services add-iam-policy-binding $SERVICE_NAME \
  --region $REGION \
  --project $PROJECT_ID \
  --member=serviceAccount:service-$PROJECT_NUMBER@gcp-sa-discoveryengine.iam.gserviceaccount.com \
  --role=roles/run.invoker

echo ""
echo "=== Step 5: Verify agent card ==="
echo "Testing: $SERVICE_URL/.well-known/agent.json"
sleep 5  # wait for new revision
curl -s -H "Authorization: Bearer $(gcloud auth print-identity-token)" \
  "$SERVICE_URL/.well-known/agent.json" | python3 -m json.tool

echo ""
echo "=== Step 6: Register in Gemini Enterprise ==="
echo "Use the following agent card JSON in Gemini Enterprise:"
echo ""
cat <<EOF
{
  "protocolVersion": "0.3.0",
  "name": "Travel Agent A2A",
  "description": "A travel advisory agent that provides comprehensive weather, safety, and currency exchange information for international destinations.",
  "url": "$SERVICE_URL",
  "version": "1.0.0",
  "capabilities": {},
  "skills": [
    {
      "id": "get_weather",
      "name": "Get Weather Information",
      "description": "Retrieves current weather conditions for any international destination.",
      "tags": ["Travel", "Weather"],
      "examples": ["What is the weather like in Tokyo?"]
    },
    {
      "id": "get_travel_advisory",
      "name": "Get Travel Advisory",
      "description": "Provides safety and travel advisory information for international destinations.",
      "tags": ["Travel", "Safety"],
      "examples": ["Is it safe to travel to Egypt?"]
    },
    {
      "id": "get_currency_rate",
      "name": "Get Currency Exchange Rate",
      "description": "Retrieves currency exchange rates from USD to a destination currency.",
      "tags": ["Travel", "Currency"],
      "examples": ["What is the exchange rate from USD to EUR?"]
    }
  ],
  "defaultInputModes": ["text/plain"],
  "defaultOutputModes": ["text/plain"]
}
EOF

echo ""
echo "=== Done ==="
echo "1. Copy the agent card JSON above"
echo "2. Go to Gemini Enterprise > your app > Agents > Add > Custom agent via A2A"
echo "3. Paste the JSON and configure with identity token auth"