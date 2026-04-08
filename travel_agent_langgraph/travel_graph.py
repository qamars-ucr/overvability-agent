"""Pure LangGraph Travel Agent with Model Armor.

This module contains the LangGraph StateGraph — the actual agent logic.
It has ZERO ADK dependencies. It's pure LangGraph + LangChain + Model Armor.

The ADK wrapper in agent.py calls this as a tool, keeping both frameworks clean.
"""


from typing import Annotated, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_google_vertexai import ChatVertexAI
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from model_armor_guard import ModelArmorGuard
from tools import get_currency_rate, get_travel_advisory, get_weather

SYSTEM_INSTRUCTION = """You are an expert travel advisor. Help users plan their \
international trips by providing comprehensive information about their destinations.

When a user mentions a destination, proactively provide:
1. Current weather conditions using the get_weather tool
2. Travel advisory/safety information using the get_travel_advisory tool
3. Currency exchange rates (from USD) using the get_currency_rate tool

Always call ALL THREE tools for any destination query to give the user a complete picture.
Present the information in a clear, organized manner.

If a user asks about multiple destinations, compare them side by side.

For currency queries, ask what the user's home currency is if not specified (default to USD).

Be conversational and helpful. If a tool returns an error, acknowledge it gracefully and \
provide what information you can from the other tools."""


# --- Define LangChain tools ---

@tool
def weather_tool(city: str) -> dict:
    """Get the current weather for a given city."""
    return get_weather(city)

@tool
def advisory_tool(country: str) -> dict:
    """Get travel advisory and safety information for a given country."""
    return get_travel_advisory(country)

@tool
def currency_tool(base_currency_code: str, target_currency_code: str) -> dict:
    """Get the exchange rate from a base currency to the target currency."""
    return get_currency_rate(base_currency_code, target_currency_code)


# --- Build the LangGraph ---

lc_tools = [weather_tool, advisory_tool, currency_tool]

llm = ChatVertexAI(
    model_name="gemini-2.5-flash",
    temperature=0,
    max_output_tokens=2048
)
llm_with_tools = llm.bind_tools(lc_tools)


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]


def agent_node(state: AgentState):
    messages = [SystemMessage(content=SYSTEM_INSTRUCTION)] + state["messages"]
    return {"messages": [llm_with_tools.invoke(messages)]}


graph = StateGraph(AgentState)
graph.add_node("agent", agent_node)
graph.add_node("tools", ToolNode(lc_tools))
graph.add_edge(START, "agent")
graph.add_conditional_edges("agent", tools_condition)
graph.add_edge("tools", "agent")

compiled_graph = graph.compile()

# --- Model Armor guard ---
guard = ModelArmorGuard()


def run_travel_query(user_query: str) -> str:
    """Run a travel query through Model Armor + LangGraph.

    This is the single entry point called by the ADK wrapper.
    It screens input, runs the graph, screens output, and returns text.
    """
    # Screen input
    input_result = guard.screen_input(user_query)
    if input_result["blocked"]:
        return input_result["message"]

    # Run the LangGraph
    result = compiled_graph.invoke({
        "messages": [HumanMessage(content=user_query)]
    })

    # Extract output text
    output_text = ""
    messages = result.get("messages", [])
    if messages:
        last = messages[-1]
        if hasattr(last, "content"):
            content = last.content
            if isinstance(content, str):
                output_text = content
            elif isinstance(content, list):
                output_text = " ".join(
                    c.get("text", "") for c in content if isinstance(c, dict)
                )

    # Screen output
    output_result = guard.screen_output(output_text)
    if output_result["blocked"]:
        return output_result["message"]

    return output_text
