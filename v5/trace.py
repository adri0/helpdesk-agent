"""Play a returning customer against the v5 helpdesk and print every Event.

    python trace.py                         # the two-visit story, Gemini
    python trace.py --offline               # scripted models, no API key
    python trace.py --offline --confirm yes # answer the confirmation without a prompt
    python trace.py "Please cancel order A-1043"

The story: the same customer writes twice, in two separate sessions. On the first
visit they start a return and ask for replies in Polish. On the second visit, the helpdesk
already knows their language (user: state) and finds the earlier ticket (Memory).

When billing's change_order workflow pauses for confirmation, the script shows you the
question as the customer, then resumes the same session with your answer.
Lines starting with [tool_audit] come from the plugin.
"""

import argparse
import asyncio
import json
import os
import re
import sys
from typing import AsyncGenerator

from dotenv import load_dotenv
from google.adk import Agent, Runner
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.memory import InMemoryMemoryService
from google.adk.sessions import InMemorySessionService
from google.genai import types

from helpdesk.agent import app

# One customer, two visits, each in a new session.
EXAMPLES = [
    "I'd like to return order A-1042, the shoes don't fit. Please reply in Polish from now on.",
    "Hi again, any news on the return for A-1042 from last time?",
]

BILLING_WORDS = {"order", "charge", "refund", "payment", "invoice", "cancel", "return"}
RETURN_WORDS = {"return"}
CANCEL_WORDS = {"cancel"}
EARLIER_WORDS = {"again", "last", "earlier", "before"}


class ScriptedLlm(BaseLlm):
    """A fake model for running without an API key; `role` is the agent it plays.

    Only the model is fake: the change_order workflow, its routes, pause and resume, transfers,
    MCP server, callbacks, plugin, Events and state are all real.
    """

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
        past = _json(result)
        ticket = re.search(r"return (R-[A-Z]-\d{4})", past)
        if ticket is None:
            return "I couldn't find an earlier ticket about that."
        return (f"Yes, I found it: in our last conversation you opened return {ticket.group(1)}. "
                "We'll refund you as soon as the item reaches our warehouse.")
    if name == "search_help_articles":
        match = re.search(r'\\"body\\": \\"(.*?)\\"', json.dumps(result))
        return match.group(1) if match else "I couldn't find a help article for that."
    return None  # transfer_to_agent, remember_language: nothing to say yet


def _json(value) -> str:
    """JSON for printing; load_memory returns a pydantic model, not a dict."""
    return json.dumps(value, default=lambda o: o.model_dump(mode="json"))


def _text(text: str) -> LlmResponse:
    return LlmResponse(content=types.Content(role="model", parts=[types.Part(text=text)]))


def use_scripted_models(agent: Agent) -> None:
    """Give the agent and all its sub-agents a scripted model."""
    agent.model = ScriptedLlm(model="scripted", role=agent.name)
    for sub_agent in agent.sub_agents:
        use_scripted_models(sub_agent)


# Colours for a terminal; plain text when the output is piped or NO_COLOR is set.
COLOUR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
BOLD, DIM, RED, GREEN, YELLOW, MAGENTA, CYAN = "1", "2", "31", "32", "33", "35", "36"


def paint(text: str, *codes: str) -> str:
    return f"\033[{';'.join(codes)}m{text}\033[0m" if COLOUR else text


def label(name: str, *codes: str) -> str:
    """A part's label, in cyan and padded so the values line up."""
    return paint(f"{name:<14}", *(codes or (CYAN,)))


def said(who: str, text: str) -> str:
    """A message someone wrote, in green."""
    return f"{paint(who + ':', BOLD, GREEN)} {paint(text, GREEN)}"


def header(n: int, **fields: str) -> str:
    """An Event's first line: its number in yellow, then where it comes from."""
    return paint(f"Event {n}", BOLD, YELLOW) + "".join(
        f"{paint(' · ' + key + '=', DIM)}{paint(value, MAGENTA)}" for key, value in fields.items())


def describe(event) -> str:
    """One readable line per part of an Event."""
    lines = []
    for part in (event.content.parts if event.content else []) or []:
        if part.function_call and part.function_call.name == "adk_request_input":
            lines.append(f"{label('PAUSED', BOLD, RED)}waiting for the customer to confirm")
        elif part.function_call:
            lines.append(f"{label('tool call')}{paint(part.function_call.name, BOLD)}"
                         f"({json.dumps(dict(part.function_call.args))})")
        elif part.function_response and part.function_response.name == "load_memory":
            memories = part.function_response.response["result"].memories
            texts = [" ".join(p.text for p in m.content.parts if p.text) for m in memories]
            lines.append(f"{label('tool result')}{len(memories)} memories, e.g. {texts[-1][:60]!r}"
                         if texts else f"{label('tool result')}no memories")
        elif part.function_response:
            lines.append(f"{label('tool result')}{_json(part.function_response.response)[:90]}")
        elif part.text:
            lines.append(f"{label('text')}{paint(part.text.strip()[:110], GREEN)}")
    if event.actions and event.actions.route:
        lines.append(f"{label('route')}{paint(event.actions.route, BOLD)}")
    if event.actions and event.actions.transfer_to_agent:
        lines.append(f"{label('transfer')}→ {paint(event.actions.transfer_to_agent, MAGENTA)}")
    if event.actions and event.actions.state_delta:
        lines.append(f"{label('state_delta')}{json.dumps(event.actions.state_delta)[:100]}")
    if not lines and event.output is not None:
        lines.append(f"{label('output')}{json.dumps(event.output)[:100]}")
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
        print(f"\n{header(counter[0], node=node, author=event.author)}")
        print(body)


async def pending_confirmation(sessions: InMemorySessionService, session_id: str):
    """The confirmation request the workflow paused on, if nobody answered it yet."""
    session = await sessions.get_session(
        app_name="helpdesk", user_id="customer-1", session_id=session_id)
    asked, answered = {}, set()
    for event in session.events:
        for call in event.get_function_calls():
            if call.name == "adk_request_input":
                asked[call.id] = call
        for response in event.get_function_responses():
            answered.add(response.id)
    pending = [call for call_id, call in asked.items() if call_id not in answered]
    return pending[-1] if pending else None


async def ask(runner, sessions, message: str, confirm_answer: str | None) -> None:
    session = await sessions.create_session(app_name="helpdesk", user_id="customer-1")
    # A new session already holds the customer's user: state from earlier ones.
    known = {k: v for k, v in session.state.items() if k.startswith("user:")}
    print(f"\n{paint('=== new session', BOLD, CYAN)}"
          f"{paint(' · state at start: ', DIM)}{json.dumps(known)}")
    print(said("USER", message))
    counter = [0]
    await run(runner, session.id,
              types.Content(role="user", parts=[types.Part(text=message)]), counter)
    call = await pending_confirmation(sessions, session.id)
    if call is None:
        return
    print(f"\n  {said('HELPDESK', call.args['message'])}")
    answer = confirm_answer or input(f"  {paint('USER:', BOLD, GREEN)} ")
    if confirm_answer:
        print(f"  {said('USER', answer)}")
    print(paint("  (the answer resumes the paused workflow in the same session)", DIM))
    reply = types.Content(role="user", parts=[types.Part(function_response=types.FunctionResponse(
        id=call.id, name=call.name, response={"result": answer}))])
    await run(runner, session.id, reply, counter)


async def main(messages: list[str], offline: bool, confirm_answer: str | None) -> None:
    if offline:
        use_scripted_models(app.root_agent)
    sessions = InMemorySessionService()
    # v5: a memory service lets SaveToMemoryPlugin store sessions and
    # load_memory search them. adk run and adk web give you one too.
    runner = Runner(app=app, session_service=sessions, memory_service=InMemoryMemoryService())
    try:
        for message in messages:
            await ask(runner, sessions, message, confirm_answer)
    finally:
        await runner.close()  # also stops the MCP server subprocess


if __name__ == "__main__":
    load_dotenv(os.path.join(os.path.dirname(__file__), "helpdesk", ".env"))
    p = argparse.ArgumentParser()
    p.add_argument("message", nargs="?", help="one message instead of the examples")
    p.add_argument("--offline", action="store_true",
                   help="use scripted models instead of Gemini (no API key needed)")
    p.add_argument("--confirm", choices=["yes", "no"],
                   help="the customer's answer to the confirmation, instead of asking")
    args = p.parse_args()
    asyncio.run(main([args.message] if args.message else EXAMPLES, args.offline, args.confirm))
