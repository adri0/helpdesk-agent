"""The helpdesk, unchanged since v5: it remembers returning customers.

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
from helpdesk.specialists import LANGUAGE, block_card_numbers, make_billing, make_tech
from helpdesk.tools import remember_language

root_agent = Agent(
    name="helpdesk",
    model=MODEL,
    description="Front desk: routes each customer question to the right specialist.",
    instruction=(
        "You are the helpdesk of an online shop. Don't answer questions "
        "yourself: transfer each one to the specialist that fits it best. "
        "Before you transfer, if the customer asks to be answered in a "
        "particular language, call remember_language with it. "
        # "Don't answer yourself" left helpdesk no way to end a conversation:
        # when a specialist sent a question back, it transferred it again,
        # and helpdesk and tech passed it back and forth.
        # This gives it a way to finish when no specialist can help.
        "If no specialist fits the question, or a specialist has sent it "
        "back to you, don't transfer it again: answer briefly yourself, "
        "saying that the shop's helpdesk can't help with that."
        # The coordinator answers greetings and fallbacks itself, so it needs
        # the customer's language too, not only the specialists.
    ) + LANGUAGE,
    tools=[remember_language],  # v5
    sub_agents=[make_billing(), make_tech()],
    before_model_callback=block_card_numbers,
)

app = App(
    name="helpdesk",
    root_agent=root_agent,
    plugins=[ToolAuditPlugin(), SaveToMemoryPlugin()],
)
