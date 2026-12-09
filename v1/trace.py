"""Answer one message with the helpdesk agent and print every Event.

This is section 1's "what happens when one agent answers one message",
as a script:

    python trace.py                                   # real Gemini model
    python trace.py --offline                         # scripted model, no API key
    python trace.py "Where is my order A-1043?"       # your own message
"""

import argparse
import asyncio
import json
import os
from typing import AsyncGenerator

from dotenv import load_dotenv
from google.adk import Runner
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.sessions import InMemorySessionService
from google.genai import types

from helpdesk.agent import root_agent


class ScriptedLlm(BaseLlm):
    """A fake model for running without an API key.

    First turn: asks for lookup_order. Second turn: answers from the result.
    Only the model is fake: the Runner, tool call, Events and state are real.
    """

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        last = llm_request.contents[-1].parts[0]
        if last.function_response is None:
            yield LlmResponse(content=types.Content(role="model", parts=[
                types.Part(function_call=types.FunctionCall(
                    name="lookup_order", args={"order_id": "A-1042"}))]))
            return
        o = last.function_response.response
        text = (f"Good news: order {o['order_id']} has {o['status']} with "
                f"{o['carrier']} and should arrive by {o['eta']}.")
        yield LlmResponse(content=types.Content(
            role="model", parts=[types.Part(text=text)]))


def describe(event) -> str:
    """One readable line per Event."""
    lines = []
    for part in (event.content.parts if event.content else []) or []:
        if part.function_call:
            lines.append(f"tool call     {part.function_call.name}"
                         f"({json.dumps(dict(part.function_call.args))})")
        elif part.function_response:
            lines.append(f"tool result   {json.dumps(part.function_response.response)}")
        elif part.text:
            lines.append(f"text          {part.text.strip()}")
    if event.actions and event.actions.state_delta:
        lines.append(f"state_delta   {json.dumps(event.actions.state_delta)}")
    return "\n".join(f"  {l}" for l in lines) or "  (no content)"


async def main(message: str, offline: bool) -> None:
    if offline:
        root_agent.model = ScriptedLlm(model="scripted")

    sessions = InMemorySessionService()
    runner = Runner(agent=root_agent, app_name="helpdesk", session_service=sessions)
    session = await sessions.create_session(app_name="helpdesk", user_id="customer-1")

    print(f"USER: {message}\n")
    n = 0
    async for event in runner.run_async(
        user_id="customer-1",
        session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part(text=message)]),
        yield_user_message=True,  # show the user message as Event 1 too
    ):
        n += 1
        print(f"Event {n} · author={event.author}")
        print(describe(event))

    session = await sessions.get_session(
        app_name="helpdesk", user_id="customer-1", session_id=session.id)
    print(f"\nSession state after the run: {json.dumps(session.state)}")
    print(f"Events stored in the session: {len(session.events)}")


if __name__ == "__main__":
    load_dotenv(os.path.join(os.path.dirname(__file__), "helpdesk", ".env"))
    p = argparse.ArgumentParser()
    p.add_argument("message", nargs="?", default="Where is my order A-1042?")
    p.add_argument("--offline", action="store_true",
                   help="use a scripted model instead of Gemini (no API key needed)")
    args = p.parse_args()
    asyncio.run(main(args.message, args.offline))
