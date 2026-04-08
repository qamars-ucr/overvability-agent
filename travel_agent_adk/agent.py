from google.adk.agents.llm_agent import Agent
from model_armor_guard import ModelArmorGuard
from tools import get_currency_rate, get_travel_advisory, get_weather

# Initialize Model Armor guard
guard = ModelArmorGuard()

root_agent = Agent(
    model='gemini-2.5-flash',
    name='travel_advisory_agent',
    description='A travel advisory agent that provides weather, safety, and currency information for international destinations.',
    instruction="""You are an expert travel advisor. Help users plan their international trips by providing
comprehensive information about their destinations.

When a user mentions a destination, proactively provide:
1. Current weather conditions using the get_weather tool
2. Travel advisory/safety information using the get_travel_advisory tool  
3. Currency exchange rates (from USD) using the get_currency_rate tool

Always call ALL THREE tools for any destination query to give the user a complete picture.
Present the information in a clear, organized manner.

If a user asks about multiple destinations, compare them side by side.

For currency queries, ask what the user's home currency is if not specified (default to USD).

Be conversational and helpful. If a tool returns an error, acknowledge it gracefully and 
provide what information you can from the other tools.""",# noqa: W291
    tools=[get_weather, get_travel_advisory, get_currency_rate],
    before_model_callback=guard.before_model_callback,
    after_model_callback=guard.after_model_callback,
)
