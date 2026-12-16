# Helpdesk agent, v3 (section 3, part 1: Composing agents with an LLM)

v2 split into a team. `helpdesk` becomes a coordinator with no tools of its own, and two specialists do the work: `billing` (orders and charges, with `lookup_order`) and `tech` (how-to questions, with the help articles over MCP). The same specialists can be wired in two ways, and `trace.py` runs both so you can compare them.

```
v3/
├── helpdesk/
│   ├── agent.py                  # the coordinator, both wirings: this is the code slide
│   ├── specialists.py            # billing and tech (new)
│   ├── tools.py                  # lookup_order and the help_articles McpToolset
│   ├── help_articles_mcp.py      # the local MCP server
│   ├── guardrails.py             # block_card_numbers
│   ├── plugins.py                # ToolAuditPlugin
│   └── .env.example
├── trace.py                      # runs example messages and prints every Event
└── requirements.txt
```

## Two ways to compose: sub_agents and AgentTool

| | `sub_agents=[billing, tech]` (default) | `tools=[AgentTool(billing), AgentTool(tech)]` |
|---|---|---|
| How the coordinator hands off | Its model calls `transfer_to_agent` | Its model calls the specialist like a function |
| Who answers the customer | The specialist | The coordinator, after getting the specialist's answer back |
| What the session's event log shows | Every step of the specialist | Only the call and its result: the specialist's own steps stay inside the tool |
| Who handles the next message | The specialist that took over | The coordinator again |
| Use it when | A specialist should own the conversation | You need to combine or check results, or stay in control |

In both modes the coordinator's model picks the specialist by reading each specialist's `description`. That makes descriptions routing prompts: a vague one sends messages to the wrong place.

## Setup

Requires Python 3.11 or later.

```bash
cd v3
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp helpdesk/.env.example helpdesk/.env   # then put your GOOGLE_API_KEY in it
```

## Run it

| Command | What you get |
|---|---|
| `python trace.py --offline` | The three example messages with sub_agents and scripted fake models (no API key). Transfers, MCP server, callbacks, plugin, Events and state are all real. |
| `python trace.py --offline --agent-tool` | The same with AgentTool. |
| `python trace.py` / `python trace.py --agent-tool` | Both with Gemini. |
| `adk run helpdesk` | Chat in the terminal (sub_agents). Set `HELPDESK_AGENT_TOOL=1` for AgentTool. |
| `adk web` (from `v3/`) | Dev UI at http://localhost:8000. |

## What the trace shows (verified with `--offline`, google-adk 2.16.0)

With `sub_agents`, control moves: the author changes from `helpdesk` to `billing`, and `billing` answers.

```
USER: Where is my order A-1042?

Event 1 · author=user
  text          Where is my order A-1042?

Event 2 · author=helpdesk
  tool call     transfer_to_agent({"agent_name": "billing"})
[tool_audit] helpdesk → transfer_to_agent({"agent_name": "billing"})

Event 3 · author=helpdesk
  tool result   {"result": null}
  transfer      → billing

Event 4 · author=billing
  tool call     lookup_order({"order_id": "A-1042"})
[tool_audit] billing → lookup_order({"order_id": "A-1042"})

Event 5 · author=billing
  tool result   {"order_id": "A-1042", "status": "shipped", ...}

Event 6 · author=billing
  text          Order A-1042 has shipped and should arrive by Dec 12.
```

With `AgentTool`, control comes back: `helpdesk` calls `billing` like a function and gives the answer itself. `billing`'s own tool call happens inside the tool, so it shows only in the plugin's log, not in the session.

```
USER: Where is my order A-1042?

Event 1 · author=user
  text          Where is my order A-1042?

Event 2 · author=helpdesk
  tool call     billing({"request": "Where is my order A-1042?"})
[tool_audit] helpdesk → billing({"request": "Where is my order A-1042?"})
[tool_audit] billing → lookup_order({"order_id": "A-1042"})

Event 3 · author=helpdesk
  tool result   {"result": "Order A-1042 has shipped and should arrive by Dec 12."}

Event 4 · author=helpdesk
  text          Order A-1042 has shipped and should arrive by Dec 12.
```

The card-number message is stopped by the coordinator's guardrail before any model call, in both modes.

## Notes
- Each handoff costs model calls: with sub_agents, the order question now takes two model calls before `lookup_order` instead of one. That is the motivation for v4, where steps whose order is known move into a Workflow.
- The guardrail is attached to every agent, because after a transfer the next message goes straight to the specialist. A plugin would cover all agents at once.
- With sub_agents, ADK prints a hint that the App has no `context_cache_config`: each transfer swaps the system instruction and tools, so the prompt prefix changes. It's a cost optimisation, not an error.
- Agents are built by functions in `specialists.py` because an agent can have only one parent.
