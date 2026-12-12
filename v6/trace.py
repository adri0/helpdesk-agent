"""Play a returning customer against the v6 helpdesk and print every Event.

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

from dotenv import load_dotenv
from google.adk import Runner
from google.adk.memory import InMemoryMemoryService
from google.adk.sessions import InMemorySessionService
from google.genai import types

from helpdesk.agent import app
from scripted_models import to_json, use_scripted_models

# One customer, two visits, each in a new session.
EXAMPLES = [
    "I'd like to return order A-1042, the shoes don't fit. Please reply in Polish from now on.",
    "Hi again, any news on the return for A-1042 from last time?",
]

def describe(event) -> str:
    """One readable line per part of an Event."""
    lines = []
    for part in (event.content.parts if event.content else []) or []:
        if part.function_call and part.function_call.name == "adk_request_input":
            lines.append("PAUSED        waiting for the customer to confirm")
        elif part.function_call:
            lines.append(f"tool call     {part.function_call.name}"
                         f"({json.dumps(dict(part.function_call.args))})")
        elif part.function_response and part.function_response.name == "load_memory":
            memories = part.function_response.response["result"].memories
            texts = [" ".join(p.text for p in m.content.parts if p.text) for m in memories]
            lines.append(f"tool result   {len(memories)} memories, e.g. {texts[-1][:60]!r}"
                         if texts else "tool result   no memories")
        elif part.function_response:
            lines.append(f"tool result   {to_json(part.function_response.response)[:90]}")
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
    print(f"\n=== new session · state at start: {json.dumps(known)}")
    print(f"USER: {message}")
    counter = [0]
    await run(runner, session.id,
              types.Content(role="user", parts=[types.Part(text=message)]), counter)
    call = await pending_confirmation(sessions, session.id)
    if call is None:
        return
    print(f"\n  HELPDESK: {call.args['message']}")
    answer = confirm_answer or input("  USER: ")
    if confirm_answer:
        print(f"  USER: {answer}")
    print("  (the answer resumes the paused workflow in the same session)\n")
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
