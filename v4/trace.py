"""Send messages to the v4 helpdesk workflow and print every Event.

    python trace.py                        # four example messages, Gemini
    python trace.py --offline              # scripted models, no API key
    python trace.py --offline --approve no # answer the approval without a prompt
    python trace.py "I want a refund for order A-1042"

When a refund pauses for approval, the script switches to the back office:
it finds the pending request in the stored session, asks you (as a staff
member) to decide, and resumes the customer's session with the decision.
Lines starting with [tool_audit] come from the plugin.
"""

import argparse
import asyncio
import json
import os
import re
from typing import AsyncGenerator

from dotenv import load_dotenv
from google.adk import Agent, Runner
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.sessions import InMemorySessionService
from google.genai import types

from helpdesk.agent import app

EXAMPLES = [
    "Where is my order A-1042?",
    "I'd like a refund for order A-1042, the shoes don't fit.",
    "Please refund order A-1043.",
    "Refund A-1042 to my card 4111 1111 1111 1111.",
]

BILLING_WORDS = {"order", "charge", "refund", "payment", "invoice"}


class ScriptedLlm(BaseLlm):
    """A fake model for running without an API key; `role` is the agent it plays.

    Only the model is fake: the workflow, routing, pause and resume, transfers,
    MCP server, callbacks, plugin, Events and state are all real.
    """

    role: str

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        last = llm_request.contents[-1].parts[0]
        if last.function_response:
            text = _reply_to_tool(last)
            if text is not None:
                yield _text(text)
                return
        message = _first_text(llm_request)
        order = re.search(r"[A-Z]-\d{4}", message)
        if self.role == "classify":
            category = "refund" if "refund" in message.lower() else "other"
            yield _text(json.dumps({"category": category,
                                    "order_id": order.group() if order else None}))
            return
        if self.role == "draft_reply":
            refund = json.loads(re.search(r"\{.*\}", message).group())
            yield _text(f"Good news: we've refunded {refund['amount_eur']:.2f} EUR "
                        f"for order {refund['order_id']}. It should reach you in 5 to 7 days.")
            return
        if self.role == "helpdesk":
            words = set(re.findall(r"[a-z]+", message.lower()))
            target = "billing" if words & BILLING_WORDS else "tech"
            call = types.FunctionCall(name="transfer_to_agent", args={"agent_name": target})
        elif self.role == "billing":
            call = types.FunctionCall(name="lookup_order",
                                      args={"order_id": order.group() if order else ""})
        else:
            call = types.FunctionCall(name="search_help_articles", args={"query": message})
        yield LlmResponse(content=types.Content(role="model", parts=[types.Part(function_call=call)]))


def _first_text(llm_request: LlmRequest) -> str:
    for content in llm_request.contents:
        for part in content.parts or []:
            if part.text:
                return part.text
    return ""


def _reply_to_tool(part: types.Part) -> str | None:
    name, result = part.function_response.name, part.function_response.response
    if name == "lookup_order":
        return (f"Order {result['order_id']} has {result['status']} and "
                f"should arrive by {result['eta']}.")
    if name == "search_help_articles":
        match = re.search(r'\\"body\\": \\"(.*?)\\"', json.dumps(result))
        return match.group(1) if match else "I couldn't find a help article for that."
    return None  # transfer_to_agent: nothing to say


def _text(text: str) -> LlmResponse:
    return LlmResponse(content=types.Content(role="model", parts=[types.Part(text=text)]))


def use_scripted_models(node) -> None:
    """Give every LLM agent in the workflow (and its sub-agents) a scripted model."""
    children = list(node.graph.nodes) if getattr(node, "graph", None) else []
    if isinstance(node, Agent):
        node.model = ScriptedLlm(model="scripted", role=node.name)
        children += list(node.sub_agents)
    for child in children:
        use_scripted_models(child)


def describe(event) -> str:
    """One readable line per part of an Event."""
    lines = []
    for part in (event.content.parts if event.content else []) or []:
        if part.function_call and part.function_call.name == "adk_request_input":
            lines.append("PAUSED        waiting for a staff decision (not shown to the customer)")
        elif part.function_call:
            lines.append(f"tool call     {part.function_call.name}"
                         f"({json.dumps(dict(part.function_call.args))})")
        elif part.function_response:
            lines.append(f"tool result   {json.dumps(part.function_response.response)[:90]}")
        elif part.text:
            lines.append(f"text          {part.text.strip()[:110]}")
    if event.actions and event.actions.route:
        lines.append(f"route         {event.actions.route}")
    if event.actions and event.actions.transfer_to_agent:
        lines.append(f"transfer      → {event.actions.transfer_to_agent}")
    if event.actions and event.actions.state_delta:
        lines.append(f"state_delta   {json.dumps(event.actions.state_delta)[:100]}")
    if not lines and event.output is not None:
        lines.append(f"output        {json.dumps(event.output)[:100]}")
    return "\n".join(f"  {l}" for l in lines)


async def run(runner: Runner, session_id: str, message: types.Content, counter: list[int]) -> None:
    """Run one turn and print its events."""
    async for event in runner.run_async(
        user_id="customer-1", session_id=session_id, new_message=message
    ):
        body = describe(event)
        if not body:
            continue  # skip bookkeeping events with nothing to show
        counter[0] += 1
        node = event.node_info.path.split("/")[-1].split("@")[0] if event.node_info else "-"
        print(f"Event {counter[0]} · node={node} · author={event.author}")
        print(body)


async def pending_approvals(sessions: InMemorySessionService, session_id: str):
    """Approval requests in a stored session that nobody has answered yet."""
    session = await sessions.get_session(
        app_name="helpdesk", user_id="customer-1", session_id=session_id)
    asked, answered = {}, set()
    for event in session.events:
        for call in event.get_function_calls():
            if call.name == "adk_request_input":
                asked[call.id] = call
        for response in event.get_function_responses():
            answered.add(response.id)
    return [call for call_id, call in asked.items() if call_id not in answered]


async def staff_review(runner, sessions, session_id: str, answer: str | None, counter) -> None:
    """The back office: finds the paused workflow in the session store and answers it.

    This is a different person from the customer. In a real app it would be a
    staff tool reading the same session service; here it runs in the same script.
    """
    for call in await pending_approvals(sessions, session_id):
        print("\n  ---- BACK OFFICE (a staff member, not the customer) ----")
        print(f"  {call.args['message']}")
        decision = answer or input("  Approve? yes/no: ").strip().lower()
        if answer:
            print(f"  Approve? yes/no: {decision}")
        response = {"approved": decision in ("yes", "y"), "reviewer": "dana@shop.example"}
        print(f"  Resuming the customer's session with {json.dumps(response)}")
        print("  ---- back to the customer's conversation ----\n")
        reply = types.Content(role="user", parts=[types.Part(function_response=types.FunctionResponse(
            id=call.id, name=call.name, response=response))])
        await run(runner, session_id, reply, counter)


async def ask(runner, sessions, message: str, approve_answer: str | None) -> None:
    session = await sessions.create_session(app_name="helpdesk", user_id="customer-1")
    print(f"\nUSER: {message}")
    counter = [0]
    await run(runner, session.id,
              types.Content(role="user", parts=[types.Part(text=message)]), counter)
    await staff_review(runner, sessions, session.id, approve_answer, counter)


async def main(messages: list[str], offline: bool, approve_answer: str | None) -> None:
    if offline:
        use_scripted_models(app.root_agent)
    sessions = InMemorySessionService()
    runner = Runner(app=app, session_service=sessions)
    try:
        for message in messages:
            await ask(runner, sessions, message, approve_answer)
    finally:
        await runner.close()  # also stops the MCP server subprocess


if __name__ == "__main__":
    load_dotenv(os.path.join(os.path.dirname(__file__), "helpdesk", ".env"))
    p = argparse.ArgumentParser()
    p.add_argument("message", nargs="?", help="one message instead of the examples")
    p.add_argument("--offline", action="store_true",
                   help="use scripted models instead of Gemini (no API key needed)")
    p.add_argument("--approve", choices=["yes", "no"],
                   help="the staff decision, instead of asking in the terminal")
    args = p.parse_args()
    asyncio.run(main([args.message] if args.message else EXAMPLES, args.offline, args.approve))
