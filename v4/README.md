# Helpdesk agent, v4 (section 3, part 2: Composing agents with code)

v3 let LLMs decide everything: the coordinator picks a specialist, and the specialist picks its tools. That's fine for questions, but cancelling an order or starting a return changes real orders and moves money, so those steps must always run in the same order and follow the shop's rules. v4 keeps v3's team as it is and gives `billing` one new tool, `change_order`, which is a `Workflow`. The LLM still decides *what* the customer wants; inside the workflow, code decides what is allowed, the customer confirms, and only then does anything change. Customers never ask for a refund directly: it follows from a cancellation (immediately) or a return (once the item is back).

```
v4/
├── helpdesk/
│   ├── agent.py                  # root_agent: the v3 coordinator, unchanged
│   ├── config.py                 # MODEL
│   ├── specialists.py            # billing (now with change_order) and tech
│   ├── change_order.py           # the change_order Workflow and its steps (new): this is the code slide
│   ├── tools.py                  # orders, lookup_order, help_articles, cancel_order and create_return (new)
│   ├── help_articles_mcp.py      # the local MCP server
│   ├── guardrails.py             # card-number check
│   ├── plugins.py                # ToolAuditPlugin
│   └── .env.example
├── trace.py                      # runs example messages, asks you to confirm as the customer, prints every Event
└── requirements.txt
```

## The shape

```
helpdesk (coordinator)
├── billing ── tools: lookup_order, change_order (Workflow)
└── tech ───── tools: help_articles (MCP)
```

```python
change_order = Workflow(
    name="change_order",
    description="Cancel an order or start a return. ...",
    input_schema=OrderChange,          # order_id, action: "cancel" | "return"
    edges=[
        ("START", check_order),
        (check_order, {"POSSIBLE": confirm, "NOT_POSSIBLE": report}),
        (confirm, apply_change),
        (apply_change, report),
    ],
)

billing = Agent(..., tools=[lookup_order, change_order])
```

Putting a `Workflow` in an agent's `tools` wraps it as a tool (ADK's `NodeTool`). Its `input_schema` becomes the tool's arguments, which billing's model fills in, and the output of its last node comes back to billing as the tool result. Billing then writes the reply.

| Node | Kind | What it does |
|---|---|---|
| `check_order` | code | The shop's policy, based on the order status (table below). Saves what will happen to `ctx.state` |
| `confirm` | human | Echoes what will happen, then `yield RequestInput(...)` pauses until the customer answers. The answer is the node's output |
| `apply_change` | code | On an explicit yes, calls `cancel_order` (which issues the refund) or `create_return` |
| `report` | code | The single exit: its output (`done`, `kept` or `not_possible`) is the tool result |

The policy in `check_order`:

| Order status | What the customer can do | Refund |
|---|---|---|
| processing (not shipped) | Cancel | Issued immediately by `cancel_order` |
| shipped (in transit) | Nothing yet: wait for delivery, then return | None |
| delivered, within 14 days | Start a return and get a label | Issued by the warehouse once the item arrives (outside this flow) |
| delivered, more than 14 days ago | Nothing: the return window has closed | None |

The sample orders cover these cases: A-1043 is processing, A-1044 is in transit, and A-1042 was delivered 6 days ago. Dates are relative to today, so the return window behaves the same whenever you run the demo.

How data moves: the tool's arguments are the first node's `node_input`, and each node's output is the next node's `node_input`. A type hint converts it (`check_order(ctx, node_input: OrderChange)` receives an `OrderChange`). Data needed further along, like what will happen after the confirmation, goes in `ctx.state`.

## Human in the loop: the customer confirms

`confirm` pauses the workflow with `RequestInput`, even though the workflow is running inside billing's tool call. The request is stored as an event in the session, and the customer's next message (a `FunctionResponse` to the `adk_request_input` call, which `adk run`, `adk web` and `trace.py` send for you) resumes the workflow from there. The workflow finishes, its result goes back to billing as the `change_order` tool response, and billing answers.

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
| `adk web` (from `v4/`) | Dev UI at http://localhost:8000, with the transfer, the tool call and the pause. |

## What the trace shows (verified with `--offline --confirm yes`, google-adk 2.16.0)

A cancellation is routed to billing as in v3, billing calls the workflow, the workflow pauses for the customer, and resumes in the same session:

```
USER: Please cancel order A-1043, I ordered the wrong size.

Event 1 · node=helpdesk · author=helpdesk
  tool call     transfer_to_agent({"agent_name": "billing"})
[tool_audit] helpdesk → transfer_to_agent({"agent_name": "billing"})

Event 2 · node=helpdesk · author=helpdesk
  tool result   {"result": null}
  transfer      → billing

Event 3 · node=billing · author=billing
  tool call     change_order({"order_id": "A-1043", "action": "cancel"})
[tool_audit] billing → change_order({"order_id": "A-1043", "action": "cancel"})

Event 4 · node=check_order · author=change_order
  route         POSSIBLE
  state_delta   {"order_change": {"action": "cancel", "order_id": "A-1043", "amount_eur": 120.0}}

Event 5 · node=confirm · author=change_order
  PAUSED        waiting for the customer to confirm

  HELPDESK: Order A-1043 (120.00 EUR) hasn't shipped yet. I can cancel it and refund the full amount to your original payment method. Shall I go ahead? (yes/no)
  USER: yes
  (the answer resumes the paused workflow in the same session)
[tool_audit] billing → change_order({"order_id": "A-1043", "action": "cancel"})

Event 6 · node=apply_change · author=change_order
  state_delta   {"order_change_status": "cancelled"}

Event 7 · node=report · author=change_order
  output        {"outcome": "done", "action": "cancelled", "order_id": "A-1043", "refund_eur": 120.0}

Event 8 · node=billing · author=billing
  tool result   {"outcome": "done", "action": "cancelled", "order_id": "A-1043", "refund_eur": 120.0}

Event 9 · node=billing · author=billing
  text          Done: order A-1043 is cancelled, and 120.00 EUR is on its way back to you.
  state_delta   {"last_reply": "Done: order A-1043 is cancelled, and 120.00 EUR is on its way back to you."}
```

The other examples:
- "Where is my order A-1044?": helpdesk transfers to billing, which calls `lookup_order`, exactly as in v3.
- "I'd like to return order A-1042, the shoes don't fit.": the same steps as the cancellation, but `check_order` offers a return. After the yes, `create_return` opens return R-A-1042 with a label link, and billing says the refund follows once the item reaches the warehouse.
- "Can I still cancel order A-1044?": `check_order` routes NOT_POSSIBLE because the order is in transit, so the customer is never asked. Billing explains why.
- "Cancel A-1043 and refund it to my card 4111 …": the coordinator's `before_model_callback` refuses it, so no model is called at all.

With `--confirm no`, `apply_change` returns `kept` and billing answers "No problem, order A-1043 stays as it is." Nothing changes.

## Notes
- Two layers, on purpose: LLMs route (coordinator → billing → which tool), and code acts. A wrong routing decision can at worst ask the customer something; it can't skip the policy or the confirmation, because those live inside the workflow.
- The pause is durable: the workflow's progress is stored in the session's events, and resuming replays it from there. With a persistent session service (for example a database instead of `InMemorySessionService`), the answer can come much later. The offline trace only tests resuming within one process.
- When the workflow resumes, ADK runs billing's `change_order` call again with the same arguments, so `[tool_audit]` prints it twice. The workflow itself picks up after `confirm`; `check_order` doesn't run again.
- The coordinator now has a `description`. v3 left it empty, so its specialists saw a blank entry for the agent they can transfer back to.
- Don't catch `BaseException` in a node: the pause is implemented as an exception, and catching it would swallow the pause.
- v4 changes the sample orders (A-1042 is now delivered, and A-1044 is new), so v1 to v3 keep their own data.
