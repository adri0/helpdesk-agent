"""v2 of the helpdesk agent: more tools (over MCP), a guardrail and a plugin."""

import os
import sys

from google.adk import Agent
from google.adk.apps import App
from google.adk.tools.mcp_tool import McpToolset, StdioConnectionParams
from mcp import StdioServerParameters

from .guardrails import block_card_numbers
from .plugins import ToolAuditPlugin
from .tools import lookup_order

# The help-article knowledge base, as a local MCP server started over stdio.
help_articles = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=[os.path.join(os.path.dirname(__file__), "help_articles_server.py")],
        ),
    ),
)

root_agent = Agent(
    name="helpdesk",
    model="gemini-3.5-flash",
    description="Answers customer questions about orders and how the shop works.",
    instruction=(
        "You are the helpdesk of an online shop. "
        "For questions about an order, call lookup_order with the order number. "
        "For how-to questions, call search_help_articles and answer from the "
        "articles. Answer in one or two friendly sentences. "
        "If they ask about an order without a number, ask for it."
    ),
    tools=[lookup_order, help_articles],      # a function and an MCP server
    before_model_callback=block_card_numbers,  # guardrail for this agent
    output_key="last_reply",
)

# An App bundles the agent with plugins that apply to every agent in it.
# adk run / adk web pick up `app` when it exists.
app = App(name="helpdesk", root_agent=root_agent, plugins=[ToolAuditPlugin()])
