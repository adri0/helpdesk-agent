"""The helpdesk's specialists, billing and tech.

Each one is built by a function, because an agent can have only one parent.
"""

from google.adk import Agent
from google.adk.tools import load_memory

from helpdesk.change_order import change_order
from helpdesk.config import MODEL
from helpdesk.guardrails import block_card_numbers
from helpdesk.tools import help_articles, lookup_order

# v5: {user:language?} is filled in from state before every model call. The
# "?" makes it optional: it's empty until the customer's language is known.
LANGUAGE = (
    " The customer's chosen language for every reply: {user:language?}. If a "
    "language is given there, always reply in it, even when the customer "
    "writes in another language. If it's empty, reply in the language the "
    "customer writes in."
)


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
            "is no order number, ask for it. If the customer mentions an "
            "earlier conversation, call load_memory with the order number to "
            "see their past tickets."
        ) + LANGUAGE,
        # Part of the same fix: the specialist always ends the run with an
        # answer instead of transferring the question back to helpdesk.
        disallow_transfer_to_parent=True,
        # v4: a Workflow in tools becomes a tool that runs the whole graph.
        # v5: load_memory searches the customer's past sessions.
        tools=[lookup_order, change_order, load_memory],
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
            "two friendly sentences. "
            # Without this fallback, tech had nothing to say when no article
            # matched, so it handed the question back to helpdesk, which sent
            # it straight back to tech: a loop that only ended when Gemini hit
            # its rate limit ("How to check the product catalog?").
            "If no article covers the question, say that you don't have an "
            "article about it and suggest contacting our support team."
        ) + LANGUAGE,
        # Part of the same fix: the specialist always ends the run with an
        # answer instead of transferring the question back to helpdesk.
        disallow_transfer_to_parent=True,
        tools=[help_articles],
        before_model_callback=block_card_numbers,
        output_key="last_reply",
    )
