"""v4 of the helpdesk: v3's team, plus a workflow for changing orders.

The coordinator and its specialists are the same as in v3. What's new is that
billing can now cancel orders and start returns. Those steps change real orders
and move money, so they don't run as free LLM tool calls: billing calls the
change_order workflow, where code applies the policy and the customer confirms
before anything changes. The LLM decides what the customer wants; the workflow
decides what is allowed and does it.
"""

from google.adk import Agent
from google.adk.apps import App

from helpdesk.config import MODEL
from helpdesk.plugins import ToolAuditPlugin
from helpdesk.specialists import block_card_numbers, make_billing, make_tech

root_agent = Agent(
    name="helpdesk",
    model=MODEL,
    # v3 left this empty, so the specialists saw a blank description for
    # the agent they can transfer back to.
    description="Front desk: routes each customer question to the right specialist.",
    instruction=(
        "You are the helpdesk of an online shop. Don't answer questions "
        "yourself: transfer each one to the specialist that fits it best. "
        # "Don't answer yourself" left helpdesk no way to end a conversation:
        # when a specialist sent a question back, it transferred it again, and
        # helpdesk and tech passed it back and forth. This gives it a way to
        # finish when no specialist can help.
        "If no specialist fits the question, or a specialist has sent it "
        "back to you, don't transfer it again: answer briefly yourself, "
        "saying that the shop's helpdesk can't help with that."
    ),
    sub_agents=[make_billing(), make_tech()],
    before_model_callback=block_card_numbers,
)

app = App(name="helpdesk", root_agent=root_agent, plugins=[ToolAuditPlugin()])
