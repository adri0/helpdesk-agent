# Helpdesk agent, v4 (section 3, part 2: Composing agents with code)

v3 handled every message by letting an LLM decide what happens next. That's fine for questions, but cancelling an order or starting a return changes real orders and moves money, so those steps must always run in the same order and follow the shop's rules. v4 puts a `Workflow` in front: code decides the steps and applies the policy, LLMs are used only where judgment or language is needed, and the customer confirms before anything changes. Customers never ask for a refund directly: it follows from a cancellation (immediately) or a return (once the item is back). Messages that aren't cancellations or returns still go to the v3 helpdesk coordinator, which is now one node of the workflow.

```
v4/
├── helpdesk/
│   ├── agent.py                  # the Workflow: this is the code slide
│   ├── nodes.py                  # the code steps (new)
│   ├── specialists.py            # LLM agents: v3's coordinator and specialists, plus classify and draft_reply (new)
│   ├── tools.py                  # orders, lookup_order, help_articles, cancel_order and create_return (new)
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
        (route_ticket, {"ORDER_CHANGE": check_order, "OTHER": helpdesk}),
        (check_order, {"POSSIBLE": confirm, "NOT_POSSIBLE": send_reply}),
        (confirm, apply_change),
        (apply_change, {"DONE": draft_reply, "KEPT": send_reply}),
        (draft_reply, send_reply),
    ],
)
```

| Node | Kind | What it does |
|---|---|---|
| `screen` | code | Refuses card numbers before any model sees them (v2's guardrail, now a graph step) |
| `classify` | LLM | Reads the free-text message and returns a `Ticket` (`output_schema`): cancel, return or other, plus the order number |
| `route_ticket` | code | Emits `Event(route="ORDER_CHANGE")` or `Event(route="OTHER")` |
| `helpdesk` | LLM | The v3 coordinator with `billing` and `tech`, unchanged, as a single node |
| `check_order` | code | The shop's policy, based on the order status (table below). Saves what will happen to `ctx.state` |
| `confirm` | human | Echoes what will happen, then `yield RequestInput(...)` pauses the workflow until the customer answers. The answer is the node's output |
| `apply_change` | code | On an explicit yes, calls `cancel_order` (which issues the refund) or `create_return` |
| `draft_reply` | LLM | Writes the reply about what was just done |
| `send_reply` | code | The single exit of the workflow's own paths: shows the reply to the customer |

The policy in `check_order`:

| Order status | What the customer can do | Refund |
|---|---|---|
| processing (not shipped) | Cancel | Issued immediately by `cancel_order` |
| shipped (in transit) | Nothing yet: wait for delivery, then return | None |
| delivered, within 30 days | Start a return and get a label | Issued by the warehouse once the item arrives (outside this flow) |
| delivered, more than 30 days ago | Nothing: the return window has closed | None |

The sample orders cover these cases: A-1043 is processing, A-1044 is in transit, and A-1042 was delivered 6 days ago. Dates are relative to today, so the return window behaves the same whenever you run the demo.

How data moves: each node's output is the next node's `node_input`, and a type hint converts it (`route_ticket(ctx, node_input: Ticket)` receives a `Ticket`). Data needed further along, like what will happen after the confirmation, goes in `ctx.state`.

## Human in the loop: the customer confirms

`confirm` pauses the workflow with `RequestInput`. The request is stored as an event in the session, and the customer's next message (a `FunctionResponse` to the `adk_request_input` call, which `adk run`, `adk web` and `trace.py` send for you) resumes the workflow from there. The answer becomes `confirm`'s output.

Letting the customer confirm is safe because the decision was already made in code: `check_order` applied the policy and fixed the amount, so the customer can only confirm or decline something that's allowed anyway. If a step needed a staff member's approval instead, the pause would have to be routed to a back-office tool, because whoever answers the request in the session resumes the workflow.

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
| `python trace.py --offline` | Five example messages with scripted fake models (no API key). When a cancellation or return pauses, you answer as the customer in the terminal. Everything except the models is real ADK. |
| `python trace.py --offline --confirm yes` (or `no`) | The same without the prompts. |
| `python trace.py` | With Gemini. |
| `adk run helpdesk` | Chat in the terminal (needs a Gemini key). The confirmation appears as `[HITL input]` and your next line answers it. |
| `adk web` (from `v4/`) | Dev UI at http://localhost:8000, with the graph and the pause. |

## What the trace shows (verified with `--offline --confirm yes`, google-adk 2.16.0)

A cancellation goes through the checks, pauses for the customer's confirmation, and resumes in the same session:

```
USER: Please cancel order A-1043, I ordered the wrong size.
Event 1 · node=screen · author=triage
  route         OK
Event 2 · node=classify · author=classify
  text          {"category": "cancel", "order_id": "A-1043"}
  state_delta   {"ticket": {"category": "cancel", "order_id": "A-1043"}}
Event 3 · node=route_ticket · author=triage
  route         ORDER_CHANGE
Event 4 · node=check_order · author=triage
  route         POSSIBLE
  state_delta   {"order_change": {"action": "cancel", "order_id": "A-1043", "amount_eur": 120.0}}
Event 5 · node=confirm · author=triage
  PAUSED        waiting for the customer to confirm

  HELPDESK: Order A-1043 (120.00 EUR) hasn't shipped yet. I can cancel it and refund the full amount to your original payment method. Shall I go ahead? (yes/no)
  USER: yes
  (the answer resumes the paused workflow in the same session)

Event 6 · node=apply_change · author=triage
  route         DONE
  state_delta   {"order_change_status": "cancelled"}
Event 7 · node=draft_reply · author=draft_reply
  text          Done: order A-1043 is cancelled, and 120.00 EUR is on its way back to you.
Event 8 · node=send_reply · author=triage
  text          Done: order A-1043 is cancelled, and 120.00 EUR is on its way back to you.
```

The other examples each take a different route:
- "I'd like to return order A-1042, the shoes don't fit.": the same steps, but `check_order` offers a return. After the yes, `create_return` opens return R-A-1042 with a label link, and the reply says the refund follows once the item reaches the warehouse.
- "Can I still cancel order A-1044?": `check_order` routes NOT_POSSIBLE because the order is in transit. The customer is never asked, and no LLM writes the reply.
- "Where is my order A-1044?": `route_ticket` (OTHER) → `helpdesk`, which transfers to `billing`, exactly as in v3.
- "Cancel A-1043 and refund it to my card 4111 …": `screen` routes BLOCKED, so no model is called at all.

With `--confirm no`, `apply_change` routes KEPT and `send_reply` answers "No problem, order A-1043 stays as it is." Nothing changes and no LLM is called.

## Notes
- Agents inside a workflow run in single-turn mode and see only their `node_input`, not the whole conversation. That's why `screen` and `route_ticket` pass the customer's text on explicitly.
- The pause is durable: the workflow's progress is stored in the session's events, and resuming replays it from there. With a persistent session service (for example a database instead of `InMemorySessionService`), the answer can come much later. The offline trace only tests resuming within one process.
- The coordinator now has a `description`. v3 left it empty, so its specialists saw a blank entry for the agent they can transfer back to.
- Don't catch `BaseException` in a node: the pause is implemented as an exception, and catching it would swallow the pause.
- v4 changes the sample orders (A-1042 is now delivered, and A-1044 is new), so v1 to v3 keep their own data.
