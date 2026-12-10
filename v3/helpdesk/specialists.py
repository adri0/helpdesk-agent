"""The specialist agents the helpdesk coordinator hands work to.

Each one is built by a function, because an agent can have only one parent:
the sub-agent version and the AgentTool version each get their own copies.
"""

from google.adk import Agent

from helpdesk.guardrails import block_card_numbers
from helpdesk.tools import help_articles, lookup_order

MODEL = "gemini-3.5-flash-lite"


def make_billing() -> Agent:
    return Agent(
        name="billing",
        model=MODEL,
        # The coordinator's model reads this description to decide where to
        # send a message: it is a routing prompt.
        description="Orders, delivery status, charges, payments and refunds.",
        instruction=(
            "You handle billing and order questions for an online shop. "
            "Call lookup_order with the order number and answer in one or two "
            "friendly sentences. If there is no order number, ask for it."
        ),
        tools=[lookup_order],
        before_model_callback=block_card_numbers,
        output_key="last_reply",
    )


def make_tech() -> Agent:
    return Agent(
        name="tech",
        model=MODEL,
        description=(
            "How-to questions about using the shop: accounts, passwords, "
            "delivery addresses, returns."
        ),
        instruction=(
            "You answer how-to questions for an online shop. "
            "Call search_help_articles and answer from the articles in one or "
            "two friendly sentences."
        ),
        tools=[help_articles],
        before_model_callback=block_card_numbers,
        output_key="last_reply",
    )
