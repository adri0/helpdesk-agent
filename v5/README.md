# Helpdesk agent, v5 (section 4: State and memory)

v4 forgets the customer as soon as a conversation ends. v5 remembers them, using two of ADK's storage layers and one scratchpad:

| What | Where it's kept | Lives for | In v5 |
|---|---|---|---|
| The customer's language | State, `user:language` | This customer, across all their sessions | `remember_language` on the coordinator sets it; every agent's instruction, the coordinator's included, reads `{user:language?}` |
| Past tickets | Memory | Searchable from any later session | `SaveToMemoryPlugin` stores each conversation; `billing` searches it with `load_memory` |
| The pending order change | State, `order_change` (no prefix) | This session | Unchanged from v4. It must survive the confirmation pause, which ends the run |
| A tool-call counter | State, `temp:tool_calls` | This run only, never saved | `ToolAuditPlugin` counts calls and prints the total after each run |

The agents, the `change_order` workflow and the policy are the same as in v4.

```
v5/
├── helpdesk/
│   ├── agent.py                  # the coordinator (now with remember_language and LANGUAGE) and the App with SaveToMemoryPlugin (new)
│   ├── specialists.py            # billing (now with load_memory) and tech, LANGUAGE in their instructions (new)
│   ├── config.py                 # MODEL
│   ├── plugins.py                # SaveToMemoryPlugin and the temp: counter (new)
│   ├── tools.py                  # remember_language (new)
│   ├── change_order.py           # the v4 workflow, unchanged
│   ├── help_articles_mcp.py      # the local MCP server
│   ├── guardrails.py             # card-number check
│   └── .env.example
├── trace.py                      # one customer, two visits
└── requirements.txt
```

## State prefixes

State is a dictionary on the session, and a key's prefix decides who shares it:

| Prefix | Shared by | Example |
|---|---|---|
| none | This session | `order_change`, `last_reply` |
| `user:` | Every session of the same user | `user:language` |
| `app:` | Every session of every user | (not used here; for example the current return window) |
| `temp:` | This run only (one customer message); never saved | `temp:tool_calls` |

Writing `user:language` from a tool is a plain assignment, and ADK files it under the user:

```python
def remember_language(language: str, tool_context: ToolContext) -> dict:
    tool_context.state["user:language"] = language
    return {"remembered": language}
```

Reading it needs no code: ADK fills `{user:language?}` in an instruction from state before every model call. The `?` makes it optional, so the template doesn't fail before the language is known.

Why the pending order change is not `temp:`: the confirmation pause ends the run, and the customer's "yes" arrives in a new run. A `temp:` key would be gone by then. Anything that has to survive a human-in-the-loop pause belongs in session state.

## Memory

State holds known keys; Memory is searched. `SaveToMemoryPlugin` hands the session to the memory service after every run, and `billing` has ADK's built-in `load_memory` tool, which searches the same user's past sessions:

```python
class SaveToMemoryPlugin(BasePlugin):
    async def after_run_callback(self, *, invocation_context):
        memory = invocation_context.memory_service
        if memory is not None:
            await memory.add_session_to_memory(invocation_context.session)

billing = Agent(..., tools=[lookup_order, change_order, load_memory])
```

`InMemoryMemoryService` matches keywords, which is enough for an order number. A production memory service (for example Vertex AI Memory Bank) extracts facts and searches by meaning, with the same tool and the same plugin.

## Setup

Requires Python 3.11 or later.

```bash
cd v5
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp helpdesk/.env.example helpdesk/.env   # then put your GOOGLE_API_KEY in it
```

## Run it

| Command | What you get |
|---|---|
| `python trace.py --offline` | The two-visit story with scripted fake models (no API key). You answer the return confirmation as the customer. Everything except the models is real ADK. |
| `python trace.py --offline --confirm yes` | The same without the prompt. |
| `python trace.py` | With Gemini. |
| `python trace.py "Please cancel order A-1043"` | Any single message, as in v4. |
| `adk run helpdesk` / `adk web` | Chat with it (needs a Gemini key). Both provide a memory service; start a new session to see the language and the past ticket carried over. |

## What the trace shows (verified with `--offline --confirm yes`, google-adk 2.16.0)

The same customer writes twice, in two new sessions. The fake models can't translate, so they mark a reply `[in Polish]` when the instruction ADK sent them gives Polish as the customer's chosen language.

```
=== new session · state at start: {}
USER: I'd like to return order A-1042, the shoes don't fit. Please reply in Polish from now on.

Event 1 · node=helpdesk · author=helpdesk
  tool call     remember_language({"language": "Polish"})
[tool_audit] helpdesk → remember_language({"language": "Polish"})

Event 2 · node=helpdesk · author=helpdesk
  tool result   {"remembered": "Polish"}
  state_delta   {"user:language": "Polish"}

Event 3 · node=helpdesk · author=helpdesk
  tool call     transfer_to_agent({"agent_name": "billing"})
[tool_audit] helpdesk → transfer_to_agent({"agent_name": "billing"})

Event 4 · node=helpdesk · author=helpdesk
  tool result   {"result": null}
  transfer      → billing

Event 5 · node=billing · author=billing
  tool call     change_order({"order_id": "A-1042", "action": "return"})
[tool_audit] billing → change_order({"order_id": "A-1042", "action": "return"})

Event 6 · node=check_order · author=change_order
  route         POSSIBLE
  state_delta   {"order_change": {"action": "return", "order_id": "A-1042", "amount_eur": 59.9, "delivered_on": "202

Event 7 · node=confirm · author=change_order
  PAUSED        waiting for the customer to confirm
[tool_audit] 3 tool call(s) in this run

  HELPDESK: Order A-1042 was delivered on 2026-12-06. I can start a return: you'll get a prepaid return label, and we refund 59.90 EUR once the item reaches our warehouse. Shall I go ahead? (yes/no)
  USER: yes
  (the answer resumes the paused workflow in the same session)
[tool_audit] billing → change_order({"order_id": "A-1042", "action": "return"})

Event 8 · node=apply_change · author=change_order
  state_delta   {"order_change_status": "return_created"}

Event 9 · node=report · author=change_order
  output        {"outcome": "done", "action": "return_created", "order_id": "A-1042", "return_id": "R-A-1042", "labe

Event 10 · node=billing · author=billing
  tool result   {"outcome": "done", "action": "return_created", "order_id": "A-1042", "return_id": "R-A-10

Event 11 · node=billing · author=billing
  text          [in Polish] Your return R-A-1042 is open. Print your label at https://shop.example/returns/R-A-1042/label.pdf;
  state_delta   {"last_reply": "[in Polish] Your return R-A-1042 is open. Print your label at https://shop.example/r
[tool_audit] 1 tool call(s) in this run

=== new session · state at start: {"user:language": "Polish"}
USER: Hi again, any news on the return for A-1042 from last time?

Event 1 · node=helpdesk · author=helpdesk
  tool call     transfer_to_agent({"agent_name": "billing"})
[tool_audit] helpdesk → transfer_to_agent({"agent_name": "billing"})

Event 2 · node=helpdesk · author=helpdesk
  tool result   {"result": null}
  transfer      → billing

Event 3 · node=billing · author=billing
  tool call     load_memory({"query": "A-1042"})
[tool_audit] billing → load_memory({"query": "A-1042"})

Event 4 · node=billing · author=billing
  tool result   2 memories, e.g. '[in Polish] Your return R-A-1042 is open. Print your label a'

Event 5 · node=billing · author=billing
  text          [in Polish] Yes, I found it: in our last conversation you opened return R-A-1042. We'll refund you as soon as 
  state_delta   {"last_reply": "[in Polish] Yes, I found it: in our last conversation you opened return R-A-1042. We
[tool_audit] 2 tool call(s) in this run
```

What to look for:
- The second session starts with `{"user:language": "Polish"}` already in its state, although the customer never mentions it again.
- `load_memory` finds the earlier conversation by the order number, so billing can answer without calling `change_order` again.
- `[tool_audit] N tool call(s) in this run` starts from zero after each message: `temp:` is per run. The first visit counts 3 calls before the pause and 1 after it, because the "yes" is a new run.

## Notes
- The receipt upload from the outline is left out of the code on purpose: Artifacts get one mention in the talk. ADK stores uploaded files as versioned Artifacts with `SaveFilesAsArtifactsPlugin`, and an agent reads them with the `load_artifacts` tool.
- Sessions, State, Memory and Artifacts each sit behind a service. The trace uses the in-memory ones; swapping in a database session service or Vertex AI changes the `Runner`'s arguments, not the agents.
- Session storage in ADK 2.x isn't compatible with 1.x.
