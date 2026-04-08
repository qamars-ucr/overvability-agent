"""
A2A HTTP Server for Cloud Run

This serves the Travel Advisory Agent as a standard A2A HTTP endpoint
that Gemini Enterprise can call directly.
"""

import os

import uvicorn
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from agent import root_agent
from agent_card import agent_card
from agent_executor import TravelAgentExecutor

executor = TravelAgentExecutor(agent=root_agent)

handler = DefaultRequestHandler(
    agent_executor=executor,
    task_store=InMemoryTaskStore(),
)

app = A2AStarletteApplication(
    http_handler=handler,
    agent_card=agent_card,
)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app.build(), host="0.0.0.0", port=port)
