"""Send messages to the v3 helpdesk and print every Event.

    python trace.py                       # sub_agents: control transfers to a specialist
    python trace.py --agent-tool          # AgentTool: specialists are called like functions
    python trace.py --offline             # either one with a scripted model, no API key
    python trace.py "How do I reset my password?"

Compare the two modes: with sub_agents the answer's author is the specialist
(billing or tech); with AgentTool the coordinator (helpdesk) gives the answer.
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
from google.adk.apps import App
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.sessions import InMemorySessionService
from google.genai import types

from helpdesk.agent import make_helpdesk
from helpdesk.plugins import ToolAuditPlugin

EXAMPLES = [
    "Where is my order A-1042?",
    "How do I change my delivery address?",
    "Please charge my card 4111 1111 1111 1111 for order A-1043.",
]

BILLING_WORDS = {"order", "charge", "refund", "payment", "invoice"}


class ScriptedLlm(BaseLlm):
    """A fake model for running without an API key.

    `role` says which agent it plays. The coordinator picks a specialist
    from keywords; a specialist picks a tool, then answers from its result.
    Only the model is fake: transfers, AgentTool calls, the MCP server,
    callbacks, plugin, Events and state are all real.
    """

    role: str

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        last = llm_request.contents[-1].parts[0]
        text = _reply_to_tool(last) if last.function_response else None
        if text is not None:
            yield _text(text)
            return
        message = _customer_message(llm_request)
        if self.role == "helpdesk":
            words = set(re.findall(r"[a-z]+", message.lower()))
            target = "billing" if words & BILLING_WORDS else "tech"
            call = types.FunctionCall(name="transfer_to_agent", args={"agent_name": target})
        elif self.role == "helpdesk-agent-tool":
            words = set(re.findall(r"[a-z]+", message.lower()))
            target = "billing" if words & BILLING_WORDS else "tech"
            call = types.FunctionCall(name=target, args={"request": message})
        elif self.role == "billing":
            order = re.search(r"[A-Z]-\d{4}", message)
            call = types.FunctionCall(name="lookup_order",
                                      args={"order_id": order.group() if order else ""})
        else:
            call = types.FunctionCall(name="search_help_articles", args={"query": message})
        yield LlmResponse(content=types.Content(role="model", parts=[types.Part(function_call=call)]))


def _customer_message(llm_request: LlmRequest) -> str:
    """The first text the model was given: the customer's message."""
    for content in llm_request.contents:
        for part in content.parts or []:
            if part.text:
                return part.text
    return ""


def _reply_to_tool(part: types.Part) -> str | None:
    """Turn a tool result into the scripted model's answer."""
    name, result = part.function_response.name, part.function_response.response
    if name == "lookup_order":
        return (f"Order {result['order_id']} has {result['status']} and "
                f"should arrive by {result['eta']}.")
    if name == "search_help_articles":
        match = re.search(r'\\"body\\": \\"(.*?)\\"', json.dumps(result))
        return match.group(1) if match else "I couldn't find a help article for that."
    if name in ("billing", "tech"):  # AgentTool: relay the specialist's answer
        return str(result.get("result", result))
    return None  # transfer_to_agent: nothing to say


def _text(text: str) -> LlmResponse:
    return LlmResponse(content=types.Content(role="model", parts=[types.Part(text=text)]))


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
            lines.append(f"{label('tool result')}{json.dumps(part.function_response.response)[:100]}")
        elif part.text:
            lines.append(f"{label('text')}{paint(part.text.strip(), GREEN)}")
    if event.actions and event.actions.transfer_to_agent:
        lines.append(f"{label('transfer')}→ {paint(event.actions.transfer_to_agent, MAGENTA)}")
    if event.actions and event.actions.state_delta:
        lines.append(f"{label('state_delta')}{json.dumps(event.actions.state_delta)[:100]}")
    return "\n".join(f"  {l}" for l in lines) or "  (no content)"


def use_scripted_models(agent, agent_tool: bool) -> None:
    role = agent.name + ("-agent-tool" if agent.name == "helpdesk" and agent_tool else "")
    agent.model = ScriptedLlm(model="scripted", role=role)
    children = list(agent.sub_agents) + [t.agent for t in agent.tools if hasattr(t, "agent")]
    for child in children:
        use_scripted_models(child, agent_tool)


async def ask(runner: Runner, sessions: InMemorySessionService, message: str) -> None:
    session = await sessions.create_session(app_name="helpdesk", user_id="customer-1")
    print(f"\n{said('USER', message)}")
    n = 0
    async for event in runner.run_async(
        user_id="customer-1",
        session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part(text=message)]),
        yield_user_message=True,
    ):
        n += 1
        print(f"\n{header(n, author=event.author)}")
        print(describe(event))


async def main(messages: list[str], offline: bool, agent_tool: bool) -> None:
    root_agent = make_helpdesk(use_agent_tool=agent_tool)
    if offline:
        use_scripted_models(root_agent, agent_tool)
    app = App(name="helpdesk", root_agent=root_agent, plugins=[ToolAuditPlugin()])
    sessions = InMemorySessionService()
    runner = Runner(app=app, session_service=sessions)
    print("Mode:", "AgentTool" if agent_tool else "sub_agents")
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
                   help="use scripted models instead of Gemini (no API key needed)")
    p.add_argument("--agent-tool", action="store_true",
                   help="wire the specialists as AgentTools instead of sub_agents")
    args = p.parse_args()
    asyncio.run(main([args.message] if args.message else EXAMPLES, args.offline, args.agent_tool))
