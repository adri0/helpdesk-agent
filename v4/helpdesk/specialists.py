"""The LLM agents of the helpdesk: v3's coordinator and specialists.

Each one is built by a function, because an agent can have only one parent.
"""

from google.adk import Agent

from helpdesk.change_order import change_order
from helpdesk.config import MODEL
from helpdesk.guardrails import block_card_numbers
from helpdesk.tools import help_articles, lookup_order


def make_billing() -> Agent:
    return Agent(
        name="billing",
        model=MODEL,
        description=(
            "Orders, delivery status, charges and payments, and cancelling "
            "orders or returning items."
        ),
        instruction=(
            "You handle billing and order questions for an online shop. "
            "For the status of an order, call lookup_order. To cancel an order "
            "or return an item, call change_order: it checks what's allowed and "
            "asks the customer to confirm, so never promise a cancellation, "
            "return or refund yourself. Then tell the customer the outcome in "
            "two or three friendly sentences: after a cancellation, say the "
            "refund is on its way; after a return, give the label link and say "
            "the refund follows once the item reaches the warehouse. If there "
            "is no order number, ask for it."
        ),
        # v4: a Workflow in tools becomes a tool that runs the whole graph.
        tools=[lookup_order, change_order],
        before_model_callback=block_card_numbers,
        output_key="last_reply",
    )


def make_tech() -> Agent:
    return Agent(
        name="tech",
        model=MODEL,
        description=(
            "How-to questions about using the shop: accounts, passwords, "
            "delivery addresses, the return policy."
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
