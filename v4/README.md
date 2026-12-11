# Helpdesk agent, v4 (section 3, part 2: Composing agents with code)

v3 handled every message by letting an LLM decide what happens next. That's fine for questions, but refunds move money, so their steps must always run in the same order and follow the same rules. v4 puts a `Workflow` in front: code decides the steps, LLMs are used only where judgment or language is needed, and a staff member approves every refund before it's issued. Messages that aren't refunds still go to the v3 helpdesk coordinator, which is now one node of the workflow.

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
├── trace.py                      # runs example messages as the customer, then answers approvals as the back office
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
        (check_refund, {"ELIGIBLE": draft_reply, "NOT_ELIGIBLE": send_reply}),
        (draft_reply, approve, refund_if_approved, send_reply),
    ],
)
```

| Node | Kind | What it does |
|---|---|---|
| `screen` | code | Refuses card numbers before any model sees them (v2's guardrail, now a graph step) |
| `classify` | LLM | Reads the free-text message and returns a `Ticket` (`output_schema`): refund or other, plus the order number |
| `route_ticket` | code | Emits `Event(route="REFUND")` or `Event(route="OTHER")` |
| `helpdesk` | LLM | The v3 coordinator with `billing` and `tech`, unchanged, as a single node |
| `check_refund` | code | The refund policy: the order must exist and have shipped. Saves the refund to `ctx.state` |
| `draft_reply` | LLM | Writes the customer reply. The amount was already decided by code |
| `approve` | human | Tells the customer the refund is under review, then `yield RequestInput(..., response_schema=RefundDecision)` pauses the workflow until a staff member decides. The decision is the node's output |
| `refund_if_approved` | code | Calls `issue_refund` only if the decision says `approved`, and records the reviewer |
| `send_reply` | code | The single exit: shows the reply to the customer |

How data moves: each node's output is the next node's `node_input`, and a type hint converts it (`route_ticket(ctx, node_input: Ticket)` receives a `Ticket`). Data needed further along, like the refund amount after the approval, goes in `ctx.state`.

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
| `python trace.py --offline` | Four example messages with scripted fake models (no API key). When a refund pauses, the script switches to the back office, and you decide as a staff member in the terminal. Everything except the models is real ADK. |
| `python trace.py --offline --approve yes` (or `no`) | The same without the prompt. |
| `python trace.py` | With Gemini. |
| `adk run helpdesk` | Chat in the terminal (needs a Gemini key). The approval request appears as `[HITL input]` and your next line answers it, so you play both the customer and the staff member. |
| `adk web` (from `v4/`) | Dev UI at http://localhost:8000, with the graph and the pause. As with `adk run`, the one chat window shows the approval request, so you play both roles. |

## What the trace shows (verified with `--offline --approve yes`, google-adk 2.16.0)

A refund goes through every step and pauses. The customer only sees that the refund is under review. The back office then finds the pending request in the stored session, a staff member decides, and the customer's session resumes:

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
  state_delta   {"refund": {"order_id": "A-1042", "amount_eur": 59.9}}
Event 5 · node=draft_reply · author=draft_reply
  text          Good news: we've refunded 59.90 EUR for order A-1042. It should reach you in 5 to 7 days.
Event 6 · node=approve · author=triage
  text          Thanks! Your refund of 59.90 EUR for order A-1042 is waiting for a colleague's approval. ...
Event 7 · node=approve · author=triage
  PAUSED        waiting for a staff decision (not shown to the customer)

  ---- BACK OFFICE (a staff member, not the customer) ----
  [Staff approval] Refund 59.90 EUR for order A-1042? Reply that will be sent: Good news: ...
  Approve? yes/no: yes
  Resuming the customer's session with {"approved": true, "reviewer": "dana@shop.example"}
  ---- back to the customer's conversation ----

Event 8 · node=refund_if_approved · author=triage
  state_delta   {"refund_status": "refunded", "refund_reviewer": "dana@shop.example"}
Event 9 · node=send_reply · author=triage
  text          Good news: we've refunded 59.90 EUR for order A-1042. It should reach you in 5 to 7 days.
```

The other three examples each take a different route:
- "Where is my order A-1042?": `screen` → `classify` → `route_ticket` (OTHER) → `helpdesk`, which transfers to `billing`, exactly as in v3.
- "Please refund order A-1043.": `check_refund` routes NOT_ELIGIBLE because the order hasn't shipped, so no LLM writes a reply and no person is asked.
- "Refund A-1042 to my card 4111 …": `screen` routes BLOCKED, so no model is called at all.

## Who approves: the customer must not

`RequestInput` pauses the workflow and records the request as an event in the session, but ADK doesn't decide who answers it: whoever sends the matching `FunctionResponse` to that session resumes it. The dev tools (`adk run`, `adk web`) show the request in the same chat, which is fine for development, but in a real deployment that would let the customer approve their own refund. So in v4:
- The customer gets a plain message ("waiting for a colleague's approval"). The app that talks to customers must not show `adk_request_input` requests to them.
- A back-office tool reads the session from the shared session service, finds unanswered requests, and answers with a `RefundDecision` (`approved`, `reviewer`). `trace.py`'s `staff_review()` plays that tool.
- Checking that the person answering is really staff belongs to that back-office app (its login and permissions), not to the workflow.

## Notes
- Agents inside a workflow run in single-turn mode and see only their `node_input`, not the whole conversation. That's why `screen` and `route_ticket` pass the customer's text on explicitly.
- The pause is durable: the workflow's progress is stored in the session's events, and resuming replays it from there. With a persistent session service (for example a database instead of `InMemorySessionService`), the approval can come much later. The offline trace only tests resuming within one process.
- The answer to a pause is sent as a `FunctionResponse` to the `adk_request_input` call, with the same id. `response_schema` turns it into a `RefundDecision` for the next node.
- The coordinator now has a `description`. v3 left it empty, so its specialists saw a blank entry for the agent they can transfer back to.
- Don't catch `BaseException` in a node: the pause is implemented as an exception, and catching it would swallow the pause.
