"""v2 of the helpdesk agent: more tools (over MCP), a guardrail and a plugin."""

from google.adk import Agent
from google.adk.apps import App

from helpdesk.guardrails import block_card_numbers
from helpdesk.plugins import ToolAuditPlugin
from helpdesk.tools import help_articles, lookup_order

root_agent = Agent(
    name="helpdesk",
    model="gemini-3.5-flash-lite",
    description="Answers customer questions about orders and how the shop works.",
    instruction=(
        "You are the helpdesk of an online shop. "
        "For questions about an order, call lookup_order with the order number. "
        "For how-to questions, call search_help_articles and answer from the "
        "articles. Answer in one or two friendly sentences. "
        "If they ask about an order without a number, ask for it."
    ),
    tools=[lookup_order, help_articles],
    before_model_callback=block_card_numbers,
    output_key="last_reply",
)


app = App(name="helpdesk", root_agent=root_agent, plugins=[ToolAuditPlugin()])
