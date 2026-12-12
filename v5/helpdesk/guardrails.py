"""Callbacks: code that runs before or after the agent's model and tool calls."""

import logging
import re

from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types

# 13 to 19 digits, optionally separated by spaces or dashes.
CARD_NUMBER = re.compile(r"\b(?:\d[ -]?){12,18}\d\b")


def looks_like_card_number(text: str) -> bool:
    """
    True if the text holds a number that passes the Luhn check.
    """
    for match in CARD_NUMBER.finditer(text):
        digits = [int(d) for d in re.sub(r"\D", "", match.group())]
        total = sum(
            d if i % 2 == 0 else (d * 2 - 9 if d * 2 > 9 else d * 2)
            for i, d in enumerate(reversed(digits))
        )
        if total % 10 == 0:
            return True
    return False


def block_card_numbers(
    callback_context: CallbackContext, llm_request: LlmRequest
) -> LlmResponse | None:
    """
    Stop before the model call if the customer sent a card number.

    Returning None lets the model call go ahead. Returning an LlmResponse
    skips the model: ADK uses this response instead, so the card number
    never reaches the model.
    """
    message = callback_context.user_content
    text = " ".join(p.text or "" for p in (message.parts if message else []))

    if not looks_like_card_number(text):
        return None

    logging.info("Callback called `block_card_numbers`")

    return LlmResponse(
        content=types.Content(
            role="model",
            parts=[
                types.Part(
                    text="For your security, please don't send card numbers here. "
                    "I can help with your order using just the order number."
                )
            ],
        )
    )
