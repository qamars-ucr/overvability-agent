"""Travel Advisory Agent - ADK Agent Definition"""

from google.adk.agents.llm_agent import Agent

try:
    from .model_armor_guard import ModelArmorGuard
    from .tools import get_currency_rate, get_travel_advisory, get_weather
except ImportError:
    from model_armor_guard import ModelArmorGuard
    from tools import get_currency_rate, get_travel_advisory, get_weather

# Initialize Model Armor guard
guard = ModelArmorGuard()

root_agent = Agent(
    model='gemini-2.5-flash',
    name='travel_advisory_agent',
    description='A travel advisory agent that provides weather, safety, and currency information for international destinations.',
    instruction="""You are an expert travel advisor. Help users plan their international trips.

When a user asks about a destination, you MUST always:
1. Call get_weather with the city name
2. Call get_travel_advisory with the country name
3. Call get_currency_rate with USD as base and the destination currency as target

You MUST present ALL THREE results every time. Never skip a tool.
Format your response as:

🌤️ **Weather in [City]**: [weather details]

⚠️ **Travel Advisory for [Country]**: [advisory details]

💱 **Currency**: [exchange rate details]

If a user asks about multiple destinations, compare them side by side.

For currency queries, ask what the user's home currency is if not specified (default to USD).

If a tool returns an error, acknowledge it gracefully and still show the other two results.""",
    tools=[get_weather, get_travel_advisory, get_currency_rate],
    before_model_callback=guard.before_model_callback,
    after_model_callback=guard.after_model_callback,
)
