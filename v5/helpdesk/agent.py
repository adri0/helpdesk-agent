"""v5 of the helpdesk: it remembers returning customers.

The agents and the change_order workflow are the same as in v4. What's new is
where things are kept:
- user:language in state: the customer's language, carried to every later
  session (remember_language sets it, the instructions read it).
- Memory: SaveToMemoryPlugin stores each conversation, and billing searches
  past tickets with load_memory.
- temp:tool_calls: a per-run counter in ToolAuditPlugin, gone after the run.
"""

from google.adk import Agent
from google.adk.apps import App

from helpdesk.config import MODEL
from helpdesk.plugins import SaveToMemoryPlugin, ToolAuditPlugin
from helpdesk.specialists import block_card_numbers, make_billing, make_tech
from helpdesk.tools import remember_language

root_agent = Agent(
    name="helpdesk",
    model=MODEL,
    # v3 left this empty, so the specialists saw a blank description for
    # the agent they can transfer back to.
    description="Front desk: routes each customer question to the right specialist.",
    instruction=(
        "You are the helpdesk of an online shop. Don't answer questions "
        "yourself: transfer each one to the specialist that fits it best. "
        "Before you transfer, if the customer asks to be answered in a "
        "particular language, call remember_language with it."
    ),
    tools=[remember_language],  # v5
    sub_agents=[make_billing(), make_tech()],
    before_model_callback=block_card_numbers,
)

app = App(
    name="helpdesk",
    root_agent=root_agent,
    plugins=[ToolAuditPlugin(), SaveToMemoryPlugin()],
)
