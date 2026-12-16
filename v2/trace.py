"""Send messages to the v2 helpdesk agent and print every Event.

    python trace.py                                     # three example messages, Gemini
    python trace.py --offline                           # scripted model, no API key
    python trace.py "How do I reset my password?"       # your own message

The three examples show each v2 feature: a function tool, an MCP tool,
and the card-number guardrail stopping a message before the model sees it.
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
from google.adk import Runner
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.sessions import InMemorySessionService
from google.genai import types

from helpdesk.agent import app, root_agent

EXAMPLES = [
    "Where is my order A-1042?",
    "How do I change my delivery address?",
    "Please charge my card 4111 1111 1111 1111 for order A-1043.",
]


class ScriptedLlm(BaseLlm):
    """A fake model for running without an API key.

    It picks a tool from the message, then answers from the tool's result.
    Only the model is fake: the Runner, MCP server, callbacks, plugin,
    Events and state are all real.
    """

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        last = llm_request.contents[-1].parts[0]
        if last.function_response is None:
            order = re.search(r"[A-Z]-\d{4}", last.text or "")
            call = (types.FunctionCall(name="lookup_order", args={"order_id": order.group()})
                    if order else
                    types.FunctionCall(name="search_help_articles",
                                       args={"query": last.text or ""}))
            yield LlmResponse(content=types.Content(
                role="model", parts=[types.Part(function_call=call)]))
            return
        result = last.function_response.response
        if last.function_response.name == "lookup_order":
            text = (f"Order {result['order_id']} has {result['status']} and "
                    f"should arrive by {result['eta']}.")
        else:
            # MCP results arrive as text content; the scripted model just
            # reads the first article's body out of it.
            body = json.dumps(result)
            match = re.search(r'\\"body\\": \\"(.*?)\\"', body)
            text = match.group(1) if match else "I couldn't find a help article for that."
        yield LlmResponse(content=types.Content(
            role="model", parts=[types.Part(text=text)]))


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
        if part.function_call:
            lines.append(f"{label('tool call')}{paint(part.function_call.name, BOLD)}"
                         f"({json.dumps(dict(part.function_call.args))})")
        elif part.function_response:
            lines.append(f"{label('tool result')}{json.dumps(part.function_response.response)[:110]}")
        elif part.text:
            lines.append(f"{label('text')}{paint(part.text.strip(), GREEN)}")
    if event.actions and event.actions.state_delta:
        lines.append(f"{label('state_delta')}{json.dumps(event.actions.state_delta)[:110]}")
    return "\n".join(f"  {l}" for l in lines) or "  (no content)"


async def ask(runner: Runner, sessions: InMemorySessionService, message: str) -> None:
    session = await sessions.create_session(app_name="helpdesk", user_id="customer-1")
    print(f"\n{said('USER', message)}")
    n = 0
    async for event in runner.run_async(
        user_id="customer-1",
        session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part(text=message)]),
        yield_user_message=True,  # show the user message as Event 1 too
    ):
        n += 1
        print(f"\n{header(n, author=event.author)}")
        print(describe(event))


async def main(messages: list[str], offline: bool) -> None:
    if offline:
        root_agent.model = ScriptedLlm(model="scripted")
    sessions = InMemorySessionService()
    runner = Runner(app=app, session_service=sessions)  # the App brings the plugin
    try:
        for message in messages:
            await ask(runner, sessions, message)
    finally:
        await runner.close()  # also stops the MCP server subprocess


if __name__ == "__main__":
    load_dotenv(os.path.join(os.path.dirname(__file__), "helpdesk", ".env"))
    p = argparse.ArgumentParser()
    p.add_argument("message", nargs="?", help="one message instead of the three examples")
    p.add_argument("--offline", action="store_true",
                   help="use a scripted model instead of Gemini (no API key needed)")
    args = p.parse_args()
    asyncio.run(main([args.message] if args.message else EXAMPLES, args.offline))
