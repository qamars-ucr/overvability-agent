"""ADK Agent — thin shell for Gemini Enterprise compatibility.

This agent exists solely to provide the streaming_agent_run_with_events
method that Gemini Enterprise requires. All actual logic lives in
travel_graph.py (pure LangGraph + Model Armor).

Architecture:
    Gemini Enterprise → ADK Agent → travel_assistant tool → LangGraph + Model Armor
"""

from google.adk.agents import Agent
from model_armor_guard import ModelArmorGuard
from travel_graph import run_travel_query

# Initialize Model Armor for ADK-level callbacks
guard = ModelArmorGuard()


def travel_assistant(user_query: str) -> str:
    """A comprehensive travel advisor that provides weather, safety advisories,
    and currency exchange rates for international destinations.

    Use this tool for ANY travel-related question. It will automatically look up
    weather conditions, travel advisories, and currency exchange rates.

    Args:
        user_query: The user's travel question, e.g. "What is the weather in Tokyo?"

    Returns:
        A comprehensive travel information response.
    """
    return run_travel_query(user_query)


root_agent = Agent(
    name="travel_agent",
    model="gemini-2.5-flash",
    instruction=(
        "You are a travel assistant. For ALL travel-related queries, "
        "use the travel_assistant tool. Pass the user's full question "
        "to the tool and return the result directly to the user. "
        "Do not try to answer travel questions without using the tool."
    ),
    tools=[travel_assistant],
    before_model_callback=guard.before_model_callback,
    after_model_callback=guard.after_model_callback,
)
