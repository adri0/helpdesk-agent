"""The LLM agents of the helpdesk.

Each one is built by a function, because an agent can have only one parent.
"""

from typing import Literal

from google.adk import Agent
from pydantic import BaseModel, Field

from helpdesk.guardrails import block_card_numbers
from helpdesk.tools import help_articles, lookup_order

MODEL = "gemini-3.5-flash-lite"


# --- v3: the coordinator and its specialists (the "OTHER" branch) ----------


def make_billing() -> Agent:
    return Agent(
        name="billing",
        model=MODEL,
        # The coordinator's model reads this description to decide where to
        # send a message: it is a routing prompt.
        description="Orders, delivery status, charges and payments.",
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


def make_helpdesk() -> Agent:
    return Agent(
        name="helpdesk",
        model=MODEL,
        # v3 left this empty, so the specialists saw a blank description for
        # the agent they can transfer back to.
        description="Front desk: routes each customer question to the right specialist.",
        instruction=(
            "You are the helpdesk of an online shop. Don't answer questions "
            "yourself: transfer each one to the specialist that fits it best."
        ),
        sub_agents=[make_billing(), make_tech()],
        before_model_callback=block_card_numbers,
    )


# --- v4: the LLM steps of the cancel-and-return workflow -------------------


class Ticket(BaseModel):
    """What the classifier extracts from a customer message."""

    category: Literal["cancel", "return", "other"] = Field(
        description=(
            "cancel if the customer wants to cancel an order, return if they "
            "want to send an item back, else other"
        )
    )
    order_id: str | None = Field(
        default=None, description='The order number, like "A-1042", if given'
    )


def make_classifier() -> Agent:
    # Judgment step: understanding free text is what the LLM is for.
    # output_schema makes its answer a Ticket that the next node can use.
    return Agent(
        name="classify",
        model=MODEL,
        instruction=(
            "Classify the customer's message: do they want to cancel an order, "
            "return an item, or something else? Extract the order number if "
            "there is one."
        ),
        output_schema=Ticket,
        output_key="ticket",
    )


def make_reply_writer() -> Agent:
    # Language step: the LLM writes the reply; code has already decided what
    # was allowed and carried it out.
    return Agent(
        name="draft_reply",
        model=MODEL,
        instruction=(
            "You get the result of a cancellation or a return that was just "
            "processed for a customer's order. Write a short, friendly reply "
            "that confirms it. For a cancellation, say the refund is on its way. "
            "For a return, include the label link and say the refund follows "
            "once the item reaches the warehouse. Three sentences at most."
        ),
        output_key="draft_reply",
    )
