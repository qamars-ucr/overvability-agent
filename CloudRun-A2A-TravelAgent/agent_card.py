"""
Travel Advisory Agent - A2A Agent Card

The URL must be updated after Cloud Run deployment with the actual service URL.
"""

import os

from a2a.types import AgentCard, AgentSkill

# Cloud Run sets this, or override via env var
SERVICE_URL = os.environ.get(
    "A2A_AGENT_URL",
    "http://localhost:8080",  # default for local dev
)

agent_card = AgentCard(
    name="Travel Agent A2A",
    description=(
        "A travel advisory agent that provides comprehensive weather, "
        "safety, and currency exchange information for international destinations."
    ),
    url=SERVICE_URL,
    version="1.0.0",
    protocolVersion="0.3.0",
    defaultInputModes=["text/plain"],
    defaultOutputModes=["text/plain"],
    capabilities={},
    skills=[
        AgentSkill(
            id="get_weather",
            name="Get Weather Information",
            description="Retrieves current weather conditions for any international destination.",
            tags=["Travel", "Weather", "Climate"],
            examples=[
                "What is the weather like in Tokyo?",
                "Is it raining in London right now?",
                "What are the current conditions in Sydney?",
            ],
        ),
        AgentSkill(
            id="get_travel_advisory",
            name="Get Travel Advisory",
            description="Provides safety and travel advisory information for international destinations.",
            tags=["Travel", "Safety", "Advisory"],
            examples=[
                "Is it safe to travel to Colombia?",
                "Are there any travel warnings for Thailand?",
                "What is the safety level for visiting Egypt?",
            ],
        ),
        AgentSkill(
            id="get_currency_rate",
            name="Get Currency Exchange Rate",
            description="Retrieves currency exchange rates from USD to a destination currency.",
            tags=["Travel", "Currency", "Finance", "Exchange Rate"],
            examples=[
                "What is the exchange rate from USD to EUR?",
                "How much is 1 USD in Japanese Yen?",
                "What is the current USD to GBP rate?",
            ],
        ),
    ],
)
