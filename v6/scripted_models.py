"""Scripted fake models, so the helpdesk runs without an API key.

trace.py and the offline eval (tests/test_eval.py) both use them. Only the
models are fake: the change_order workflow, its routes, pause and resume,
transfers, MCP server, callbacks, plugins, Events, state and memory are real.
"""

import json
import re
from typing import AsyncGenerator

from google.adk import Agent
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types

BILLING_WORDS = {"order", "charge", "refund", "payment", "invoice", "cancel", "return"}
RETURN_WORDS = {"return"}
CANCEL_WORDS = {"cancel"}
EARLIER_WORDS = {"again", "last", "earlier", "before"}


class ScriptedLlm(BaseLlm):
    """A fake model for running without an API key; `role` is the agent it plays."""

    role: str

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        # The instruction ADK sent, after filling in {user:language?} from state.
        instruction = str(llm_request.config.system_instruction or "")
        known = re.search(r"chosen language for every reply: (\w+)\.", instruction)
        tag = f"[in {known.group(1)}] " if known else ""  # a fake model can't translate
        last = llm_request.contents[-1].parts[0]
        if last.function_response:
            text = _reply_to_tool(last)
            if text is not None:
                yield _text(tag + text)
                return
        message = _last_customer_text(llm_request)
        order = re.search(r"[A-Z]-\d{4}", message)
        words = set(re.findall(r"\w+", message.lower()))
        asked = re.search(r"reply in (\w+)", message, re.IGNORECASE)
        if self.role == "helpdesk" and asked and last.function_response is None:
            call = types.FunctionCall(name="remember_language", args={"language": asked.group(1)})
        elif self.role == "helpdesk":
            target = "billing" if words & BILLING_WORDS else "tech"
            call = types.FunctionCall(name="transfer_to_agent", args={"agent_name": target})
        elif self.role == "billing" and words & EARLIER_WORDS:
            call = types.FunctionCall(name="load_memory",
                                      args={"query": order.group() if order else message})
        elif self.role == "billing" and words & (RETURN_WORDS | CANCEL_WORDS):
            call = types.FunctionCall(name="change_order", args={
                "order_id": order.group() if order else "",
                "action": "cancel" if words & CANCEL_WORDS else "return"})
        elif self.role == "billing":
            call = types.FunctionCall(name="lookup_order",
                                      args={"order_id": order.group() if order else ""})
        else:
            call = types.FunctionCall(name="search_help_articles", args={"query": message})
        yield LlmResponse(content=types.Content(role="model", parts=[types.Part(function_call=call)]))


def _last_customer_text(llm_request: LlmRequest) -> str:
    """The customer's latest message, skipping transcripts of other agents."""
    for content in reversed(llm_request.contents):
        texts = [part.text for part in content.parts or [] if part.text]
        if content.role == "user" and texts and not texts[0].startswith("For context:"):
            return texts[0]
    return ""


def _reply_to_tool(part: types.Part) -> str | None:
    name, result = part.function_response.name, part.function_response.response
    if name == "lookup_order":
        if result["status"] == "delivered":
            return f"Order {result['order_id']} was delivered on {result['delivered_on']}."
        return (f"Order {result['order_id']} is {result['status']} and "
                f"should arrive on {result['eta']}.")
    if name == "change_order":
        if result["outcome"] == "not_possible":
            return f"Sorry, I can't do that: {result['reason']}"
        if result["outcome"] == "kept":
            return f"No problem, order {result['order_id']} stays as it is."
        if result["action"] == "cancelled":
            return (f"Done: order {result['order_id']} is cancelled, and "
                    f"{result['refund_eur']:.2f} EUR is on its way back to you.")
        return (f"Your return {result['return_id']} is open. Print your label at "
                f"{result['label_url']}; we'll refund {result['refund_eur']:.2f} EUR "
                "once the item reaches our warehouse.")
    if name == "load_memory":
        past = to_json(result)
        ticket = re.search(r"return (R-[A-Z]-\d{4})", past)
        if ticket is None:
            return "I couldn't find an earlier ticket about that."
        return (f"Yes, I found it: in our last conversation you opened return {ticket.group(1)}. "
                "We'll refund you as soon as the item reaches our warehouse.")
    if name == "search_help_articles":
        match = re.search(r'\\"body\\": \\"(.*?)\\"', json.dumps(result))
        return (match.group(1) if match else
                "I don't have a help article about that. Please contact our support team.")
    return None  # transfer_to_agent, remember_language: nothing to say yet


def to_json(value) -> str:
    """JSON for printing; load_memory returns a pydantic model, not a dict."""
    return json.dumps(value, default=lambda o: o.model_dump(mode="json"))


def _text(text: str) -> LlmResponse:
    return LlmResponse(content=types.Content(role="model", parts=[types.Part(text=text)]))


def use_scripted_models(agent: Agent) -> None:
    """Give the agent and all its sub-agents a scripted model."""
    agent.model = ScriptedLlm(model="scripted", role=agent.name)
    for sub_agent in agent.sub_agents:
        use_scripted_models(sub_agent)
