# Helpdesk agent, v4 (section 3, part 2: Composing agents with code)

v3 handled every message by letting an LLM decide what happens next. That's fine for questions, but refunds move money, so their steps must always run in the same order and follow the same rules. v4 puts a `Workflow` in front: code decides the steps and applies the refund policy, LLMs are used only where judgment or language is needed, and the customer confirms the refund details before anything is issued. Messages that aren't refunds still go to the v3 helpdesk coordinator, which is now one node of the workflow.

```
v4/
├── helpdesk/
│   ├── agent.py                  # the Workflow: this is the code slide
│   ├── nodes.py                  # the code steps (new)
│   ├── specialists.py            # LLM agents: v3's coordinator and specialists, plus classify and draft_reply (new)
│   ├── tools.py                  # lookup_order, help_articles, issue_refund (new)
│   ├── help_articles_mcp.py      # the local MCP server
│   ├── guardrails.py             # card-number check
│   ├── plugins.py                # ToolAuditPlugin
│   └── .env.example
├── trace.py                      # runs example messages, asks you to confirm as the customer, prints every Event
└── requirements.txt
```

## The workflow

```python
root_agent = Workflow(
    name="triage",
    edges=[
        ("START", screen),
        (screen, {"OK": classify, "BLOCKED": send_reply}),
        (classify, route_ticket),
        (route_ticket, {"REFUND": check_refund, "OTHER": helpdesk}),
        (check_refund, {"ELIGIBLE": confirm, "NOT_ELIGIBLE": send_reply}),
        (confirm, refund_if_confirmed),
        (refund_if_confirmed, {"REFUNDED": draft_reply, "CANCELLED": send_reply}),
        (draft_reply, send_reply),
    ],
)
```

| Node | Kind | What it does |
|---|---|---|
| `screen` | code | Refuses card numbers before any model sees them (v2's guardrail, now a graph step) |
| `classify` | LLM | Reads the free-text message and returns a `Ticket` (`output_schema`): refund or other, plus the order number |
| `route_ticket` | code | Emits `Event(route="REFUND")` or `Event(route="OTHER")` |
| `helpdesk` | LLM | The v3 coordinator with `billing` and `tech`, unchanged, as a single node |
| `check_refund` | code | The refund policy: the order must exist and have shipped. Decides the amount and saves the refund to `ctx.state` |
| `confirm` | human | Echoes the order details, then `yield RequestInput(...)` pauses the workflow until the customer answers. The answer is the node's output |
| `refund_if_confirmed` | code | Calls `issue_refund` only on an explicit yes |
| `draft_reply` | LLM | Writes the reply about the refund that was just issued |
| `send_reply` | code | The single exit: shows the reply to the customer |

How data moves: each node's output is the next node's `node_input`, and a type hint converts it (`route_ticket(ctx, node_input: Ticket)` receives a `Ticket`). Data needed further along, like the refund amount after the confirmation, goes in `ctx.state`.

## Human in the loop: the customer confirms

`confirm` pauses the workflow with `RequestInput`. The request is stored as an event in the session, and the next message the customer sends (a `FunctionResponse` to the `adk_request_input` call, which `adk run`, `adk web` and `trace.py` send for you) resumes the workflow from there. The customer's answer becomes `confirm`'s output.

Letting the customer confirm is safe here because the decision was already made in code: `check_refund` applied the policy and fixed the amount, so the customer can only confirm or cancel a refund that's allowed anyway. If a refund needed a staff member's approval instead, the pause would have to be routed to a back-office tool, because whoever answers the request in the session resumes the workflow.

## Setup

Requires Python 3.11 or later.

```bash
cd v4
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp helpdesk/.env.example helpdesk/.env   # then put your GOOGLE_API_KEY in it
```

## Run it

| Command | What you get |
|---|---|
| `python trace.py --offline` | Four example messages with scripted fake models (no API key). When a refund pauses, you answer as the customer in the terminal. Everything except the models is real ADK. |
| `python trace.py --offline --confirm yes` (or `no`) | The same without the prompt. |
| `python trace.py` | With Gemini. |
| `adk run helpdesk` | Chat in the terminal (needs a Gemini key). The confirmation appears as `[HITL input]` and your next line answers it. |
| `adk web` (from `v4/`) | Dev UI at http://localhost:8000, with the graph and the pause. |

## What the trace shows (verified with `--offline --confirm yes`, google-adk 2.16.0)

A refund goes through the checks, pauses for the customer's confirmation, and resumes in the same session:

```
USER: I'd like a refund for order A-1042, the shoes don't fit.
Event 1 · node=screen · author=triage
  route         OK
Event 2 · node=classify · author=classify
  text          {"category": "refund", "order_id": "A-1042"}
  state_delta   {"ticket": {"category": "refund", "order_id": "A-1042"}}
Event 3 · node=route_ticket · author=triage
  route         REFUND
Event 4 · node=check_refund · author=triage
  route         ELIGIBLE
  state_delta   {"refund": {"order_id": "A-1042", "amount_eur": 59.9, "carrier": "DHL"}}
Event 5 · node=confirm · author=triage
  PAUSED        waiting for the customer to confirm

  HELPDESK: Order A-1042 shipped with DHL and cost 59.90 EUR. I can refund the full amount to your original payment method. Shall I go ahead? (yes/no)
  USER: yes
  (the answer resumes the paused workflow in the same session)

Event 6 · node=refund_if_confirmed · author=triage
  route         REFUNDED
  state_delta   {"refund_status": "refunded"}
Event 7 · node=draft_reply · author=draft_reply
  text          Good news: we've refunded 59.90 EUR for order A-1042. It should reach you in 5 to 7 days.
Event 8 · node=send_reply · author=triage
  text          Good news: we've refunded 59.90 EUR for order A-1042. It should reach you in 5 to 7 days.
```

With `--confirm no`, `refund_if_confirmed` routes CANCELLED and `send_reply` answers "No problem, I won't refund order A-1042." No refund is issued and no LLM is called.

The other three examples each take a different route:
- "Where is my order A-1042?": `screen` → `classify` → `route_ticket` (OTHER) → `helpdesk`, which transfers to `billing`, exactly as in v3.
- "Please refund order A-1043.": `check_refund` routes NOT_ELIGIBLE because the order hasn't shipped, so the customer is never asked and no LLM writes a reply.
- "Refund A-1042 to my card 4111 …": `screen` routes BLOCKED, so no model is called at all.

## Notes
- Agents inside a workflow run in single-turn mode and see only their `node_input`, not the whole conversation. That's why `screen` and `route_ticket` pass the customer's text on explicitly.
- The pause is durable: the workflow's progress is stored in the session's events, and resuming replays it from there. With a persistent session service (for example a database instead of `InMemorySessionService`), the answer can come much later. The offline trace only tests resuming within one process.
- The coordinator now has a `description`. v3 left it empty, so its specialists saw a blank entry for the agent they can transfer back to.
- Don't catch `BaseException` in a node: the pause is implemented as an exception, and catching it would swallow the pause.
