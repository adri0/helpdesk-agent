---
theme: default
title: "Google ADK: Principles, Concepts and LangGraph"
info: |
  A 45-minute developer talk on Google's Agent Development Kit (ADK) 2.x,
  built around the helpdesk agent in this repo (v1/, v2/, v3/ ...).
colorSchema: dark
aspectRatio: 16/9
transition: quick-fade
lineNumbers: false
layout: cover
routeAlias: cover
---

# Google ADK

Principles, core concepts, and how it compares with LangGraph

<div class="cover-by">[Speaker name] · [Team] · [Date]</div>

<!--
Welcome. This talk is for people who build with LLMs, from those who have shipped agents to those who have only called a chat API. Goal: by the end you should understand how ADK thinks (events, state, agents and workflows), and be able to judge when you would pick it over LangGraph. Everything here reflects ADK 2.x (2.16 in Python as of early December 2026). Many tutorials online still show 1.x APIs.
-->

---
routeAlias: hook
---

# An agent is a model, some tools and a loop. So why do we need a framework?

<div class="cards3">
<div class="card rise" style="--i:0"><h3>State</h3><p class="cbody">What does the agent remember within a conversation, and across them?</p></div>
<div class="card rise" style="--i:1"><h3>Control flow</h3><p class="cbody">Which steps does the model choose, and which must always happen?</p></div>
<div class="card rise" style="--i:2"><h3>Coordination</h3><p class="cbody">How do several agents share work without stepping on each other?</p></div>
<div class="card rise" style="--i:3"><h3>Evaluation</h3><p class="cbody">How do you test something that answers differently every run?</p></div>
<div class="card rise" style="--i:4"><h3>Deployment</h3><p class="cbody">How does it pause, resume, scale and survive a restart?</p></div>
<div class="card rise" style="--i:5"><h3>Observability</h3><p class="cbody">When it goes wrong, can you see which step went wrong?</p></div>
</div>

<!--
Start with the provocative claim: you can write an agent in 30 lines of plain Python. A while loop, a model call, a dict of tools. That works for a demo. The six problems on this slide are what show up in production, and they are what a framework is really for. Ask the room: who has written their own agent loop? Who has had to debug one in production?
-->

---
routeAlias: roadmap
---

# Where we’re going

<div class="road">
<div class="rrow"><p class="rnum">01</p><p class="rtxt">Agent basics: the loop, and the agentic-to-deterministic spectrum</p><p class="rmin">5 min</p></div>
<div class="rrow"><p class="rnum">02</p><p class="rtxt">What ADK is, and the principles behind it</p><p class="rmin">6 min</p></div>
<div class="rrow"><p class="rnum">03</p><p class="rtxt">Core concepts: agents, tools, events, state, workflows</p><p class="rmin">15 min</p></div>
<div class="rrow"><p class="rnum">04</p><p class="rtxt">ADK vs LangGraph, and when to pick which</p><p class="rmin">10 min</p></div>
<div class="rrow"><p class="rnum">05</p><p class="rtxt">Demo, going to production, takeaways</p><p class="rmin">9 min</p></div>
</div>

<!--
Five parts. The core concepts section is the heart of the talk; the comparison builds on it, so I won’t compare frameworks until we share the vocabulary. Questions are welcome at any point, but I’ll keep a short Q&A at the end as well.
-->

---
routeAlias: loop
---

# The core pattern: reason, act, observe, repeat

<div class="flow">
<div class="node">User goal</div><div class="arr"></div>
<div class="node llm">Model decides<br>next step</div><div class="arr"></div>
<div class="node">Tool call</div><div class="arr"></div>
<div class="node">Observation</div>
</div>
<p class="loopnote">↺ Repeat until the model decides it can answer</p>
<p class="lede">Everything else in this talk is about managing this loop: what it remembers, who controls it, and how you test it.</p>

<!--
This is the ReAct pattern. The model reads the goal and the conversation so far, decides whether to call a tool, the runtime executes the tool, and the result goes back into the context. Loop until the model produces a final answer. For the less experienced: a ‘tool’ is just a function the model is allowed to call, described by a name, a description and a JSON schema for arguments. Key point: in this loop, the model is in control of the flow. That is powerful and also the source of most production problems.
-->

---
routeAlias: spectrum
---

# From agentic to deterministic

<div class="spec">
<div class="specbar"></div>
<div class="speclabels"><p class="small">The model decides the next step</p><p class="small">Your code decides the next step</p></div>
<div class="specgrid">
<div class="card"><h3>One agent + tools</h3><p class="cbody">Open-ended chat, research, exploration</p></div>
<div class="card"><h3>Coordinator + sub-agents</h3><p class="cbody">The model routes to specialists</p></div>
<div class="card"><h3>Graph workflow</h3><p class="cbody">Fixed routes, LLM inside some nodes</p></div>
<div class="card"><h3>Plain code</h3><p class="cbody">Deterministic steps, no model needed</p></div>
</div>
</div>
<p class="lede">Most real systems mix both: a deterministic skeleton, with agentic steps where judgment is needed.</p>

<!--
This spectrum frames the rest of the talk. Left: maximum flexibility, minimum predictability. Right: the opposite. The interesting design question is never ‘agents or workflows?’ but ‘which steps need judgment?’ Classifying a free-text ticket needs judgment. Checking whether a refund exceeds 500 euros does not. ADK 2.0’s main change is that it now covers the whole spectrum natively. Keep this picture in mind when we compare with LangGraph.
-->

---
routeAlias: what
---

# Google’s open-source, code-first framework for building, evaluating and deploying agents

<div class="stats">
<div class="stat"><p class="big">2.0</p><p class="statl">Workflow Runtime: GA in Python May 19, Go June 30, TypeScript Aug 21, 2026</p></div>
<div class="stat"><p class="big">5</p><p class="statl">Languages: Python, Java, Kotlin, Go and TypeScript</p></div>
<div class="stat"><p class="big">2.16</p><p class="statl">Latest Python release, Dec 3, 2026, on a roughly two-week cadence</p></div>
</div>

<!--
ADK, the Agent Development Kit, is Google’s open-source framework. It is the same framework Google uses for agents in its own products, and it is Apache 2.0 licensed. The 2.0 release is the big one for this talk: it replaced the 1.x hierarchical executor with a graph-based Workflow Runtime. In Python, agents now subclass BaseNode rather than BaseAgent. Release cadence is fast, about every two weeks, which is why I’ll keep pointing out what changed recently. Check pypi.org/project/google-adk for the current version before presenting.
-->

---
routeAlias: principles
---

# Six ideas that shape ADK

<div class="cards3">
<div class="card rise" style="--i:0"><h3>Code-first</h3><p class="cbody">Agents are objects you compose, test and version, not prompts in a UI</p></div>
<div class="card rise" style="--i:1"><h3>Model-agnostic</h3><p class="cbody">Tuned for Gemini, but runs other models through LiteLLM and others</p></div>
<div class="card rise" style="--i:2"><h3>Composition</h3><p class="cbody">Agents, tools and workflows nest inside each other</p></div>
<div class="card rise" style="--i:3"><h3>Batteries included</h3><p class="cbody">Dev UI, CLI, evaluation and deployment ship in the box</p></div>
<div class="card rise" style="--i:4"><h3>Open protocols</h3><p class="cbody">MCP for tools, A2A for agent-to-agent communication</p></div>
<div class="card rise" style="--i:5"><h3>Polyglot</h3><p class="cbody">Same concepts across Python, Java, Kotlin, Go and TS</p></div>
</div>

<!--
Go through these quickly; each one comes back later with code. Code-first is the most important: ADK treats agents as software. That means unit tests, code review, CI, version control. Model-agnostic: optimized for Gemini, but you can plug in Claude, GPT or open models. Some built-in tools (like Google Search grounding) only work with Gemini. Open protocols: MCP lets you reuse any MCP server as a toolset. A2A lets an ADK agent call or be called by agents built in other frameworks.
-->

---
routeAlias: agent
---

# An agent is an instruction, a model, tools and an output

<div class="two widecode">
<div class="col">
<p class="pt"><b>instruction</b>: the system prompt, can read state like {last_reply}</p>
<p class="pt"><b>model</b>: a Gemini id, or another provider via LiteLLM</p>
<p class="pt"><b>tools</b>: functions the model may call</p>
<p class="pt"><b>output_key</b>: save the answer into session state</p>
<p class="small">Try it: adk web opens a local dev UI</p>
</div>
<div class="col code-sm">

<<< @/../v1/helpdesk/agent.py python {*|11-16|9|17|18}

<p class="src">v1/helpdesk/agent.py</p>
</div>
</div>

<!--
This is a complete, runnable agent. Put it in agent.py inside a folder, run ‘adk web’ from the parent folder, and you get a chat UI with an event inspector. This is v1 of the helpdesk agent we build through the talk, imported straight from the repo. Click through: instruction, model, tools, output_key. Note output_key: the agent’s final answer is written to session state under ‘last_reply’, where later agents or workflow nodes can read it. That is the simplest way agents pass data to each other. Instructions can template state values with curly braces, for example {last_reply}. output_schema (not shown) forces structured output. Verify before presenting: the 2.0 Agent constructor changed in a few places compared to 1.x LlmAgent; check adk.dev for exact parameter names.
-->

---
routeAlias: tools
---

# Any Python function can be a tool: the docstring becomes the schema

<div class="two">
<div class="col">
<p class="pt"><b>Functions</b>: type hints and docstring</p>
<p class="pt"><b>Built-in</b>: Google Search, code execution</p>
<p class="pt"><b>OpenAPI</b>: generate tools from a spec</p>
<p class="pt"><b>McpToolset</b>: any MCP server</p>
<p class="pt"><b>AgentTool</b>: another agent as a tool</p>
<p class="pt"><b>Skills</b>: packaged instructions and resources</p>
</div>

<div class="col">

```python {*|1|2-12}
def lookup_order(order_id: str) -> dict:
    """Look up the status of a customer's order.

    Args:
        order_id: The order number, like "A-1042".

    Returns:
        The order's status, carrier, estimated delivery date and total,
        or an error if the order does not exist.
    """
    order = ORDERS.get(order_id.strip().upper())
    if order is None:
        return {"error": f"No order found with id {order_id}."}
    return {"order_id": order_id, **order}

root_agent = Agent(..., tools=[lookup_order])
```

<p class="src">from v1/helpdesk/tools.py and agent.py</p>
</div>

</div>

<!--
ADK reads the function name, the type hints and the docstring, and builds the JSON schema the model sees. So the docstring is a prompt: write it for the model. The other tool types share one interface, so the agent doesn’t care where a tool comes from. AgentTool is worth calling out: it wraps a whole agent so another agent can call it like a function and get the answer back. We’ll contrast it with sub-agents in a few slides. Gemini-only caveat: some built-in tools, like Google Search grounding, only work with Gemini models.
-->

---
routeAlias: events
---

# The Runner turns the loop into a stream of Events

<div class="two">
<div class="evlist">
<p class="ev">user message</p>
<p class="ev evm">model: call lookup_order</p>
<p class="ev">tool result: shipped</p>
<p class="ev">state_delta: category = billing</p>
<p class="ev evm">model: final answer</p>
</div>

```python
runner = Runner(
    agent=root_agent,
    app_name="support",
    session_service=InMemorySessionService(),
)

async for event in runner.run_async(
    user_id="u1",
    session_id=session.id,
    new_message=msg,
):
    print(event.author, event.content)
```

</div>
<p class="lede">Every step is an Event, appended to the session. Streaming, tracing and debugging all read the same log.</p>

<!--
This is the most important mental model in ADK. The Runner drives execution, and everything that happens is emitted as an Event: user input, model calls, tool calls, tool results, state changes, final answers. Events are appended to the session, so the session is literally the event log. State is not mutated directly; changes travel as state_delta on events, which is why state is reproducible and auditable. In 2.0, events also carry node_info and output fields, because agents now run as nodes in a workflow graph. This explains the dev UI: what you see there is just this event stream rendered. Verify before presenting: exact Runner constructor in 2.x.
-->

---
routeAlias: callbacks
---

# Hooks before and after every agent, model and tool call

<div class="two">
<div class="col">
<p class="pt"><b>Return None</b> to continue normally</p>
<p class="pt"><b>Return a value</b> to skip the call and use it instead</p>
<p class="pt"><b>Uses</b>: guardrails, caching, logging, PII redaction</p>
<p class="pt"><b>Plugins</b>: the same hooks, registered once on the App for every agent</p>
</div>

<div class="col code-sm">

```python {*|5-6|7-10|13-16}
def block_card_numbers(
    callback_context: CallbackContext, llm_request: LlmRequest
) -> LlmResponse | None:
    text = user_text(callback_context.user_content)
    if not looks_like_card_number(text):
        return None  # go on to the model
    return LlmResponse(content=types.Content(
        role="model",
        parts=[types.Part(text="Please don't send card numbers.")],
    ))  # the model is never called

root_agent = Agent(
    ...,
    before_model_callback=block_card_numbers,
)
app = App(name="helpdesk", root_agent=root_agent,
          plugins=[ToolAuditPlugin()])
```

<p class="src">simplified from v2/helpdesk/guardrails.py and agent.py</p>
</div>

</div>

<!--
Six hooks: before and after agent, before and after model, before and after tool. The contract is simple: return None and execution continues; return an object and ADK uses it instead of making the call. That is how you implement guardrails, caching, or mocking in tests. Plugins package the same hooks and apply them globally, which is the right place for cross-cutting concerns like logging, policy and telemetry. ADK 2.0 migration tip: use callbacks rather than overriding _run_async_impl on custom agents.
-->

---
routeAlias: collab
---

# Collaboration: a coordinator delegates to specialists

<div class="two">
<div class="col">
<div class="mini"><h3>sub_agents</h3><p class="cbody">The model transfers control. The specialist takes over the conversation.</p></div>
<div class="mini"><h3>AgentTool</h3><p class="cbody">The model calls the specialist like a function and gets the answer back.</p></div>
</div>

<div class="col code-sm">

```python {*|1-9|11-17}
billing = Agent(
    name="billing",
    description="Orders, delivery status, charges, payments and refunds.",
    tools=[lookup_order], ...)
tech = Agent(
    name="tech",
    description="How-to questions about using the shop: "
                "accounts, passwords, delivery addresses, returns.",
    tools=[help_articles], ...)

helpdesk = Agent(
    name="helpdesk",
    instruction="Don't answer questions yourself: transfer each "
                "one to the specialist that fits it best.",
    sub_agents=[billing, tech],
    # or: tools=[AgentTool(billing), AgentTool(tech)]
)
```

<p class="src">simplified from v3/helpdesk/specialists.py and agent.py</p>
</div>

</div>

<!--
This is the classic ADK pattern and the left side of our spectrum. The coordinator’s model reads the sub-agents’ descriptions and decides when to transfer. So descriptions are routing prompts. sub_agents versus AgentTool is the key design choice: with sub_agents, control moves to the specialist, which then talks to the user directly. With AgentTool, the coordinator stays in charge and treats the specialist like a function call. Rule of thumb: use AgentTool when you need to combine results, sub_agents when a specialist should own the conversation.
-->

---
routeAlias: transfer
---

# Under the hood, a transfer is just a tool call

<div class="twoeq wideleft">
<div class="col code-sm">
<h3>What <code>tech</code>'s model sees</h3>

```text {*|1-3|5-12|14}
You are an agent. Your internal name is "tech".
The description about you is "How-to questions about
using the shop: accounts, passwords, delivery ...".

You have a list of other agents to transfer to:

Agent name: helpdesk
Agent description:

Agent name: billing
Agent description: Orders, delivery status, charges,
payments and refunds.

+ tool: transfer_to_agent(agent_name)
```

<p class="src">added by ADK because of sub_agents=[billing, tech]</p>
</div>
<div class="col">
<p class="pt">Every agent in the tree gets a <b>transfer_to_agent</b> tool and this generated prompt block</p>
<p class="pt"><b>Targets</b>: its sub_agents, its parent and its peers, so <code>tech</code> can hand a billing question straight to <code>billing</code></p>
<p class="pt"><b>Opt out</b>: disallow_transfer_to_parent, disallow_transfer_to_peers</p>
<p class="pt"><b>AgentTool</b> adds none of this: the specialist is a plain tool with one <code>request</code> argument</p>
</div>
</div>

<p class="lede">Descriptions are routing prompts: they are copied verbatim into other agents' prompts.</p>

<!--
This is what sub_agents actually does. A transfer is not a special mechanism, it is a tool call. For every agent in the tree, ADK adds a transfer_to_agent tool and a generated block in the system prompt: the agent's own name and description, then the name and description of every agent it may transfer to. Those targets are its own sub_agents (tech has none), its parent (helpdesk, unless disallow_transfer_to_parent=True) and its peers (billing, unless disallow_transfer_to_peers=True). So tech can hand a billing question straight to billing: the tree is an LLM-driven graph, not a strict hierarchy. Note helpdesk's empty description line: v3's coordinator has no description yet, and it shows up empty in the specialists' prompts (fixed in v4). Contrast with AgentTool: none of this is added; the specialist becomes a plain function tool whose description is the tool description, with one request argument, and it can't hand off to anyone. Source: ADK 2.16, flows/llm_flows/extensions/_agent_transfer.py.
-->


---
routeAlias: v4-why
---

# Cancels and returns change orders, so code decides the steps

<div class="twoeq">
<div class="card">
<p class="tag">LLMs keep</p>
<h3>Working out what the customer wants</h3>
<p class="cbody">The v3 team stays the root: the coordinator routes, billing picks a tool and writes the reply.</p>
</div>
<div class="card accent-card">
<p class="tag tadk">Code takes</p>
<h3>Changing the order</h3>
<p class="cbody">billing gets one new tool, <code>change_order</code>, which is a Workflow: code applies the policy, the customer confirms, then the order is cancelled or a return starts.</p>
</div>
</div>

<p class="lede">Refunds are never asked for directly: they follow from a cancel (now) or a return (once the item is back).</p>

<!--
Section 3, part 2. Cancelling an order or starting a return changes real orders and moves money, so those steps must always run in the same order and follow the shop's rules. v4 keeps the v3 team exactly as it was and gives billing one new tool, change_order, which is a Workflow. The LLMs still decide what the customer wants: coordinator, then billing, then which tool. Inside the workflow, code decides what's allowed and the customer confirms. Customers never ask for a refund directly: it follows from a cancellation, immediately, or from a return, once the item reaches the warehouse.
-->

---
routeAlias: v4-graph
---

# A workflow as a tool: four lines of edges

<div class="graph">
<div class="grow"><span class="node llm">helpdesk</span><span class="arr"></span><span class="node llm">billing</span><span class="arr"></span><span class="node code">change_order(order_id, action)</span></div>
<div class="grow"><span class="glabel">POSSIBLE</span><span class="node code">check_order</span><span class="arr"></span><span class="node human">confirm</span><span class="arr"></span><span class="node code">apply_change</span><span class="arr"></span><span class="node code">report</span><span class="arr"></span><span class="node llm">billing writes the reply</span></div>
<div class="grow"><span class="glabel">NOT_POSSIBLE</span><span class="node code">check_order</span><span class="arr"></span><span class="node code">report</span></div>
<p class="legend"><span class="k-llm">■ LLM</span> <span class="k-code">■ code</span> <span class="k-human">■ customer</span></p>
</div>

<div class="code-sm">

```python {*|3|4-9|11}
change_order = Workflow(
    name="change_order",
    input_schema=OrderChange,  # order_id, action: cancel | return
    edges=[
        ("START", check_order),
        (check_order, {"POSSIBLE": confirm, "NOT_POSSIBLE": report}),
        (confirm, apply_change),
        (apply_change, report),
    ],
)

billing = Agent(..., tools=[lookup_order, change_order])
```

</div>

<p class="src">v4/helpdesk/change_order.py and specialists.py</p>

<!--
This is the whole control flow of v4. change_order is a Workflow in change_order.py, and billing lists it in its tools next to lookup_order. ADK wraps a Workflow in tools as a NodeTool: its input_schema, OrderChange with order_id and action, becomes the tool's arguments, which billing's model fills in. The last node's output, report, is the tool result, and billing writes the reply. Inside: check_order applies the shop's policy by order status (next slide). If it's possible, confirm asks the customer, apply_change calls cancel_order or create_return only on an explicit yes, and report returns the outcome. If not, check_order goes straight to report with the reason. Card numbers are still refused by the coordinator's before_model_callback, as in v3.
-->

---
routeAlias: v4-nodes
---

# Nodes are plain functions, and the policy is code

<div class="two">
<div class="col">
<p class="pt">A node returns an <b>Event</b>: <code>route</code> picks the next edge, <code>output</code> is the next node's input</p>
<p class="pt">A <b>type hint</b> converts the input: <code>node_input: OrderChange</code></p>
<p class="pt">Data needed later goes in <b>ctx.state</b></p>
<table class="tbl policy">
<thead><tr><th>Order status</th><th>Possible</th></tr></thead>
<tbody>
<tr><td>processing</td><td>cancel, refund now</td></tr>
<tr><td>in transit</td><td>nothing yet</td></tr>
<tr><td>delivered ≤ 14 days</td><td>return</td></tr>
<tr><td>older</td><td>window closed</td></tr>
</tbody>
</table>
</div>
<div class="col code-sm">

```python {*|1|3-8|9-10}
def check_order(ctx: Context, node_input: OrderChange):
    order = ORDERS.get(node_input.order_id)
    if order["status"] == "processing":
        change = {"action": "cancel", ...}
    elif delivered_within_14_days(order):
        change = {"action": "return", ...}
    else:
        return _not_possible("Order ... is on its way ...")
    ctx.state["order_change"] = change  # for later nodes
    return Event(route="POSSIBLE", output=change)
```

<p class="src">simplified from v4/helpdesk/change_order.py</p>
</div>
</div>

<!--
The code steps live in change_order.py as ordinary functions. check_order receives the tool's arguments; because of the type hint they arrive as an OrderChange. It returns an Event whose route picks the edge and whose output becomes the next node's node_input. This is the shop's policy, in code, by order status: a processing order can be cancelled with an immediate refund; an order in transit can't be changed yet; a delivered order can be returned within 14 days; after that the window is closed. The action and the amount are decided here, not by the LLM, and saved in ctx.state for the nodes after the customer's confirmation. If billing asks to cancel a delivered order, check_order turns it into a return and says so. Sample orders: A-1043 is processing, A-1044 is in transit, A-1042 was delivered 6 days ago.
-->

---
routeAlias: v4-hitl
---

# Human in the loop: the customer confirms

<div class="twoeq wideleft">
<div class="col code-sm">

```python {*|2-6|7}
def confirm(ctx: Context, node_input: dict):
    if node_input["action"] == "cancel":
        question = (f"Order {node_input['order_id']} "
            "hasn't shipped yet. I can cancel it and refund "
            "the full amount. Shall I go ahead? (yes/no)")
    else: ...  # the return: label now, refund later
    yield RequestInput(message=question, payload=node_input)
```

<p class="src">simplified from v4/helpdesk/change_order.py</p>
</div>
<div class="col code-sm">

```text {*|1-2|3-4|6-7|9-12}
Event 3 · node=billing
  tool call  change_order({"order_id": "A-1043", ...})
Event 5 · node=confirm
  PAUSED  waiting for the customer to confirm

  HELPDESK: Order A-1043 (120.00 EUR) hasn't ...
  USER: yes

Event 7 · node=report
  output  {"outcome": "done", "refund_eur": 120.0, ...}
Event 9 · node=billing
  text  Done: order A-1043 is cancelled, ...
```

<p class="src">python trace.py --offline</p>
</div>
</div>

<p class="lede">The customer can only confirm or decline: code already applied the policy and fixed the amount.</p>

<!--
confirm is a generator. It echoes what will happen, a cancellation with an immediate refund or a return with a label and a refund once the item is back, and yields RequestInput. The workflow pauses and the request is stored in the session, even though the workflow is running inside billing's tool call. The customer's answer resumes the same session and becomes this node's output, so apply_change receives "yes" or "no" and acts only on an explicit yes. On resume, ADK re-runs billing's tool call and the workflow picks up after confirm. report's output goes back to billing as the tool result, and billing writes the reply.

Key point: who answers the pause? ADK doesn't decide. Whoever sends the matching FunctionResponse to the adk_request_input call resumes the session. Here that's fine, because code already applied the policy and fixed the amount, so the customer can only confirm or decline something that's allowed anyway. If a staff member had to approve instead, the pause would need routing to a back-office tool: notify staff, let them answer in their own app with its own login, and resume the customer's session from there.

The pause is durable: progress lives in the session's events. Gotcha: the pause is implemented as an exception, so don't catch BaseException in a node.
-->

---
routeAlias: v4-routes
---

# One team, five outcomes

<table class="tbl">
<thead>
<tr><th style="width:32%">Customer message</th><th style="width:68%">What runs</th></tr>
</thead>
<tbody>
<tr><td>Please cancel A-1043</td><td>billing → change_order: processing, the customer confirms, cancelled, refund issued</td></tr>
<tr><td>I want to return A-1042</td><td>billing → change_order: delivered 6 days ago, the customer confirms, return label, refund once it's back</td></tr>
<tr><td>Can I still cancel A-1044?</td><td>billing → change_order: in transit, NOT_POSSIBLE, the customer is never asked and billing explains why</td></tr>
<tr><td>Where is my order A-1044?</td><td>billing → lookup_order, as in v3</td></tr>
<tr><td>… my card 4111 …</td><td>The coordinator's callback refuses it: no model is called at all</td></tr>
</tbody>
</table>

<p class="lede">LLMs route, code acts: a wrong routing call can at worst ask the customer something, never skip the policy.</p>

<!--
These are the five example messages in v4's trace.py --offline. A cancellation for a processing order: the coordinator transfers to billing, billing calls change_order, the customer confirms, the order is cancelled and refunded. A return for an order delivered 6 days ago does the same with a return label; the refund comes once the warehouse gets the item. An order in transit can't be changed yet, so change_order reports NOT_POSSIBLE: the customer is never asked, and billing explains why. An order question goes to billing's lookup_order, exactly as in v3. A card number is refused by the coordinator's before_model_callback before any model sees it. Two layers on purpose: LLMs route, code acts. Beyond this agent, workflows also do fan-out and fan-in with JoinNode, loops with a routed back-edge, retries with RetryConfig, and dynamic workflows written as Python (next slide).
-->

---
routeAlias: v4-pick
---

# Pick per step, and mix

<div class="cards3">
<div class="card llm-card"><p class="tag tadk">LLM</p><h3>Judgment and language</h3><p class="cbody">The coordinator routes, billing picks the tool and writes the reply</p></div>
<div class="card"><p class="tag">Code</p><h3>Known order, hard rules</h3><p class="cbody">check_order and apply_change, inside the change_order workflow</p></div>
<div class="card human-card"><p class="tag tlg">Customer</p><h3>Risky or irreversible</h3><p class="cbody">confirm: an explicit yes before an order is changed</p></div>
</div>

<p class="lede">The workflow is one tool among others: code-driven steps inside an LLM-driven team.</p>

<!--
The summary of section 3. Use an LLM where judgment or language is needed, code where the order is known or a rule must always hold, and a person, here the customer, where a step is risky or can't be undone. In v4, routing and the reply are LLM work, check_order and apply_change are code, and confirm is the customer. Tie back to the agentic-to-deterministic spectrum: real systems mix both, step by step. And back to intro slide C: use a workflow instead of more agents when you already know the order of the steps.
-->
---
routeAlias: dynamic
---

# When the graph gets unwieldy, write the control flow in Python

<div class="two">
<div class="col">
<p class="pt"><b>@node</b> turns a function into a workflow node</p>
<p class="pt"><b>ctx.run_node</b> runs a child node and returns its output</p>
<p class="pt"><b>asyncio.gather</b> runs children in parallel</p>
<p class="pt"><b>Still durable</b>: resumes after a pause or restart</p>
</div>

```python
from google.adk import Context, Workflow
from google.adk.workflow import node

@node(rerun_on_resume=True)
async def process_batch(ctx: Context,
                        node_input: list):
    drafts = await asyncio.gather(*[
        ctx.run_node(draft_reply, t,
                     use_sub_branch=True)
        for t in node_input
    ])
    if any(needs_review(d) for d in drafts):
        return await ctx.run_node(
            review_agent, drafts)
    return drafts
```

</div>

<!--
Static graphs are great until the shape depends on data: process N items, branch on complex conditions, loop until a score converges. Then a graph of edges becomes hard to read. Dynamic workflows let you write that logic as ordinary async Python. Each ctx.run_node call is still a tracked node execution, so you keep events, tracing and resumability. rerun_on_resume=True is required on a parent that calls ctx.run_node: after a pause, ADK re-runs it and replays completed children from the log rather than re-executing them. Verify before presenting: the exact signature of a @node function that takes both ctx and node_input.
-->

---
routeAlias: state
---

# Four places to keep things

<table class="tbl">
<thead>
<tr><th style="width:17%">Where</th><th style="width:43%">Lives for</th><th style="width:40%">In v5</th></tr>
</thead>
<tbody>
<tr><td>state, no prefix</td><td>This session</td><td><code>order_change</code></td></tr>
<tr><td>state, <code>user:</code></td><td>This customer, every session</td><td><code>user:language</code></td></tr>
<tr><td>state, <code>app:</code></td><td>Everyone, every session</td><td>(not used)</td></tr>
<tr><td>state, <code>temp:</code></td><td>This run only, never saved</td><td><code>temp:tool_calls</code></td></tr>
<tr><td>Memory</td><td>Searched, across sessions</td><td>past tickets, via <code>load_memory</code></td></tr>
</tbody>
</table>
<p class="small" style="margin-top:0.8rem !important">Session = one conversation and its event log. Artifacts = uploaded files, versioned (SaveFilesAsArtifactsPlugin, read with load_artifacts).</p>
<p class="small">Each sits behind a service: in-memory, database, Google Cloud. Swapping one changes the Runner, not the agents.</p>

<!--
v4 forgets the customer as soon as the conversation ends. v5 makes it remember them. State is a dictionary on the session, and the key's prefix decides who shares it: no prefix is this session, user: is this customer in every session, app: is everyone, temp: is this run only and is never saved. Memory is different: you don't read a known key, you search it. Artifacts get one sentence: uploaded files, like a photo of a receipt, become versioned Artifacts with SaveFilesAsArtifactsPlugin and an agent reads them with load_artifacts. Each of these is a service: in-memory for dev, a database, or Google Cloud. Swapping one changes the Runner's arguments, not the agents. Caveat: ADK 2.x session storage isn't compatible with 1.x.
-->

---
routeAlias: user-state
---

# <code>user:</code> state follows the customer into the next session

<div class="twoeq wideleft">
<div class="col code-sm">

```python {*|5|8-12|14-17}
# tools.py: a plain assignment, ADK files it under the user
def remember_language(
    language: str, tool_context: ToolContext
) -> dict:
    tool_context.state["user:language"] = language
    return {"remembered": language}

# specialists.py: filled from state before every model call
LANGUAGE = (
    " The customer's preferred language is: "
    "{user:language?}. Always answer in it."
)

helpdesk = Agent(
    ...,
    tools=[remember_language],
    sub_agents=[make_billing(), make_tech()],
)
```

</div>
<div class="col">
<p class="pt">The coordinator calls <b>remember_language</b> when the customer asks for a language</p>
<p class="pt">Every specialist's instruction contains <b>{user:language?}</b>; the <b>?</b> makes it optional</p>
<p class="pt">The second session starts with this state, though the customer never mentions it again:</p>

```text
=== new session · state at start:
    {"user:language": "Polish"}
```

</div>
</div>

<!--
Writing user: state is a plain assignment from a tool. The coordinator gets remember_language, and its instruction says to call it before transferring if the customer asks for a language. Reading it needs no code: ADK fills {user:language?} in the instruction from state before every model call. The question mark makes it optional, so the template doesn't fail before the language is known. In the trace, the customer asks for Polish in the first visit; the second visit is a brand new session, and its state already holds user:language. Code: v5/helpdesk/tools.py and specialists.py.
-->

---
routeAlias: memory
---

# Memory is searched, not read by key

<div class="twoeq wideleft">
<div class="col code-sm">

```python {*|1-6|8-11}
class SaveToMemoryPlugin(BasePlugin):
    async def after_run_callback(self, *, invocation_context):
        memory = invocation_context.memory_service
        if memory is not None:
            await memory.add_session_to_memory(
                invocation_context.session)

billing = Agent(
    ...,
    tools=[lookup_order, change_order, load_memory],
)
```

</div>
<div class="col">
<p class="pt">A plugin saves every conversation to the memory service after each run</p>
<p class="pt"><b>load_memory</b> is built in: it searches this customer's past sessions</p>

```text
USER: Hi again, any news on the
      return for A-1042?
→ billing: load_memory("A-1042")
  2 memories, return R-A-1042 …
```

<p class="pt">Billing answers about R-A-1042 without calling change_order</p>
</div>
</div>

<!--
State holds known keys; Memory is searched. SaveToMemoryPlugin hands the session to the memory service after every run, so every conversation becomes searchable. billing gets ADK's built-in load_memory tool, and its instruction says to use it when the customer mentions an earlier conversation. In the trace's second visit, the customer asks about the return from last time; billing searches for A-1042, finds the earlier conversation, and answers about return R-A-1042 without touching change_order. InMemoryMemoryService matches keywords, which is enough for an order number. A production memory service, like Vertex AI Memory Bank, extracts facts and searches by meaning, with the same tool and the same plugin. Code: v5/helpdesk/plugins.py and specialists.py.
-->

---
routeAlias: temp
---

# <code>temp:</code> lives for one run, and a pause ends the run

<div class="twoeq">
<div class="col">
<p class="pt"><b>temp:</b> keys are cleared after every run and never saved</p>
<p class="pt">The confirmation pause ends a run: the customer's "yes" is a <b>new run</b></p>
<p class="pt">So the pending <b>order_change</b> stays plain session state</p>
<p class="pt"><b>temp:</b> fits per-run bookkeeping, like the audit plugin's counter</p>
</div>
<div class="col code-sm">

```python
# ToolAuditPlugin.before_tool_callback
state = tool_context.state
state["temp:tool_calls"] = state.get("temp:tool_calls", 0) + 1
```

```text
… change_order → confirm: PAUSED
[tool_audit] 3 tool call(s) in this run
USER: yes
… apply_change → report
[tool_audit] 1 tool call(s) in this run
```

</div>
</div>

<!--
The trap with temp: it is cleared after every run, and a human-in-the-loop pause ends the run. When the customer answers yes, that is a new run, so a temp: key set before the pause would be gone. That's why v4 and v5 keep the pending order_change as plain session state. temp: is for things that only matter within one run; v5 uses it for the audit plugin's tool-call counter. In the trace, the first visit counts 3 calls before the pause and 1 after it, because the counter starts from zero on every customer message.
-->

---
routeAlias: bigpic
---

# One picture of ADK

<div class="bp">
<div class="flow">
<div class="node dk">Runner</div><div class="arr"></div>
<div class="node dk acc">Workflow or Agent</div><div class="arr"></div>
<div class="node dk">Tools and sub-agents</div>
</div>
<div class="down"><div class="arrd"></div><p class="small dkl">every step emits</p></div>
<div class="bar">Events: messages, tool calls, results, state_delta, route</div>
<div class="down"><div class="arrd"></div><p class="small dkl">persisted by services</p></div>
<div class="svcs">
<div class="node dk">Session and State</div>
<div class="node dk">Memory</div>
<div class="node dk">Artifacts</div>
</div>
</div>

<!--
Recap the whole core-concepts section with one diagram. The Runner executes a root, which is either an agent or a workflow. The root calls tools and other agents. Every step emits an Event. Events are persisted by pluggable services: session and state, memory, artifacts. Callbacks and plugins hook into every arrow on this diagram. If people remember one slide from the talk, it should be this one.
-->

---
routeAlias: versions
---

# The same agent, from v1 to v5

<div class="code-lg">

````md magic-move {lines: false}
```python
# v1: one instruction, one model, one tool
root_agent = Agent(
    name="helpdesk",
    model="gemini-3.5-flash",
    description="Answers customer questions about their orders.",
    instruction=(
        "You are the helpdesk of an online shop. "
        "When a customer asks about an order, call lookup_order with the "
        "order number and answer in one or two friendly sentences. "
        "If they give no order number, ask for it."
    ),
    tools=[lookup_order],
    output_key="last_reply",  # the final answer is saved to session state
)
```
```python {12-13,17}
# v2: help articles over MCP, a guardrail and a plugin
root_agent = Agent(
    name="helpdesk",
    model="gemini-3.5-flash-lite",
    description="Answers customer questions about orders and how the shop works.",
    instruction=(
        "You are the helpdesk of an online shop. "
        "For questions about an order, call lookup_order with the order number. "
        "For how-to questions, call search_help_articles and answer from the "
        "articles. Answer in one or two friendly sentences. "
    ),
    tools=[lookup_order, help_articles],
    before_model_callback=block_card_numbers,
    output_key="last_reply",
)

app = App(name="helpdesk", root_agent=root_agent, plugins=[ToolAuditPlugin()])
```
```python {5-8,10}
# v3: a coordinator that hands work to specialists
root_agent = Agent(
    name="helpdesk",
    model=MODEL,
    instruction=(
        "You are the helpdesk of an online shop. Don't answer questions "
        "yourself: transfer each one to the specialist that fits it best."
    ),
    sub_agents=[make_billing(), make_tech()],
    before_model_callback=block_card_numbers,
)

app = App(name="helpdesk", root_agent=root_agent, plugins=[ToolAuditPlugin()])
```
```python {2-5,7-17}
# v4: billing gets a workflow as a tool
billing = Agent(
    ...,
    tools=[lookup_order, change_order],
)

change_order = Workflow(
    name="change_order",
    input_schema=OrderChange,
    edges=[
        ("START", check_order),
        (check_order, {"POSSIBLE": confirm, "NOT_POSSIBLE": report}),
        (confirm, apply_change),
        (apply_change, report),
    ],
)
```
```python {4,8-9,11-12}
# v5: remembers returning customers
helpdesk = Agent(
    ...,
    tools=[remember_language],  # writes user:language
    sub_agents=[make_billing(), make_tech()],
)
billing = Agent(
    instruction=... + "{user:language?}",
    tools=[lookup_order, change_order, load_memory],
)
app = App(..., plugins=[ToolAuditPlugin(),  # temp:tool_calls
                        SaveToMemoryPlugin()])
```
````

</div>

<!--
Recap of how far the agent has come, one click per version. v1: one instruction, one tool. v2: the help-article MCP toolset joins lookup_order in the same tools list, the card-number guardrail is a before_model_callback, and the tool-audit plugin is registered once on the App. v3: the coordinator has no tools of its own; billing and tech specialists do the work as sub_agents. v4: the team stays the same, and billing gets change_order, a Workflow used as a tool, from change_order.py. v5: the coordinator gets remember_language, the specialists read {user:language?}, billing gets load_memory, and the App gets SaveToMemoryPlugin. These are trimmed copies of v1/ to v5/helpdesk files in the repo (docstrings and imports left out): update them here if the code changes.
-->

---
routeAlias: thennow
---

# The old headline was agents versus graphs. Both now do both.

<div class="twoeq">
<div class="card"><p class="eyebrow">2024–2025</p><h3>Different starting points</h3>
<p class="cbody"><b>ADK</b>: agent-first. You define agents and how they delegate.</p>
<p class="cbody"><b>LangGraph</b>: graph-first. You define a StateGraph with nodes, edges and reducers.</p></div>
<div class="card"><p class="eyebrow">2026</p><h3>Converging</h3>
<p class="cbody"><b>ADK 2.0</b>: the Workflow Runtime executes everything as a graph.</p>
<p class="cbody"><b>LangGraph 1.x</b>: prebuilt agents such as LangChain’s create_agent run on top of the graph.</p></div>
</div>
<p class="lede">So compare on state, durability, tooling and ecosystem, not on agents versus graphs.</p>

<!--
Many blog posts still say ‘ADK is agent hierarchies, LangGraph is nodes and edges’. That was true in 2025 and is out of date now. ADK 2.0 put a graph engine under everything, and commentators describe the Workflow Runtime as direct competition with LangGraph’s StateGraph. From the other side, LangChain 1.0’s create_agent is built on LangGraph, so LangGraph users get a ready-made agent loop. LangGraph is on 1.2.x in Python (1.2.22 as of mid-November 2026) and 1.7.x in JavaScript. Recent additions include per-node timeouts and error handlers (1.2.0, May 2026) and interrupt() with response_schema. So the honest comparison is about how each one models state and durability, and about ecosystem.
-->

---
routeAlias: sidebyside
---

# The same triage flow, both ways

<div class="twoeq">
<div class="col"><p class="tag tadk">ADK 2.0</p>

```python
root_agent = Workflow(
    name="triage",
    edges=[
        ("START", classify, route),
        (route, {
            "BILLING": draft_refund,
            "OTHER": escalate,
        }),
        (draft_refund, approve, send),
    ],
)
# approve: yield RequestInput(...)
```

</div>
<div class="col"><p class="tag tlg">LangGraph 1.2</p>

```python
g = StateGraph(TicketState)
g.add_node("classify", classify)
g.add_node("draft_refund", draft_refund)
g.add_node("escalate", escalate)
g.add_node("approve", approve)
g.add_edge(START, "classify")
g.add_conditional_edges("classify", route,
    {"billing": "draft_refund",
     "other": "escalate"})
g.add_edge("draft_refund", "approve")
app = g.compile(checkpointer=saver)
# approve: answer = interrupt(draft)
```

</div>
</div>
<p class="lede">ADK passes each node’s output along the edge. LangGraph nodes read and update one shared, typed state.</p>

<!--
Put the two side by side and the similarity is obvious: nodes, conditional routing, a pause for approval. The real difference is the data model. In ADK, the output of a node flows along the edge as node_input, with session state as a shared scratchpad. In LangGraph, every node receives the whole typed state object and returns partial updates, merged by reducers. LangGraph’s model is more explicit and gives fine-grained control over concurrent updates; ADK’s is lighter for pipelines. Durability: LangGraph needs a checkpointer to pause and resume; ADK persists through its session service. LangGraph’s send step is omitted to keep the slide readable.
-->

---
routeAlias: table
---

# Side by side

<table class="tbl cmp">
<thead>
<tr><th style="width:20%">Dimension</th><th style="width:40%">ADK 2.x</th><th style="width:40%">LangGraph 1.2.x</th></tr>
</thead>
<tbody>
<tr><td>Default abstraction</td><td>Agent, plus a Workflow graph for control</td><td>StateGraph of nodes over typed state</td></tr>
<tr><td>State</td><td>Session state and event log, pluggable services</td><td>Typed state, reducers, checkpointers</td></tr>
<tr><td>Pause and resume</td><td>RequestInput, tool confirmation</td><td>interrupt(), checkpoints, time travel</td></tr>
<tr><td>Dev tooling</td><td>adk web, built-in eval, user simulation</td><td>LangGraph Studio, LangSmith</td></tr>
<tr><td>Deployment</td><td>Cloud Run, GKE, Agent Runtime</td><td>LangSmith Deployment, self-hosted</td></tr>
<tr><td>Ecosystem</td><td>MCP and A2A built in, Google Cloud</td><td>LangChain integrations, MCP adapters</td></tr>
<tr><td>Languages</td><td>Python, Java, Kotlin, Go, TypeScript</td><td>Python, JavaScript and TypeScript</td></tr>
</tbody>
</table>

<!--
Walk through row by row, but don’t read it. State is the deepest difference: LangGraph’s typed state with reducers is very explicit; ADK’s event log plus state_delta is more implicit but gives you a full audit trail for free. Pause and resume: both are mature now. LangGraph has time travel, meaning you can rewind to a checkpoint and fork. ADK resumes from the event log. Deployment naming changed on both sides: LangGraph Platform is now LangSmith Deployment, and Vertex AI Agent Engine is now Agent Runtime on Gemini Enterprise Agent Platform. Languages is a real differentiator if your team writes Java, Go or Kotlin. Verified on Dec 8, 2026 against the LangGraph changelog and adk.dev; re-check before presenting.
-->

---
routeAlias: fit
---

# Where each one fits

<div class="twoeq">
<div class="card"><p class="tag tadk">Choose ADK when</p>
<ul class="lst">
<li>You run on Google Cloud or build on Gemini</li>
<li>Your team writes Java, Go or Kotlin</li>
<li>Agents must talk to other agents over A2A</li>
<li>You want dev UI, eval and deploy in one kit</li>
</ul></div>
<div class="card"><p class="tag tlg">Choose LangGraph when</p>
<ul class="lst">
<li>You need fine-grained control of state updates</li>
<li>You already use LangChain or LangSmith</li>
<li>You want provider-neutral hosting and tracing</li>
<li>You rely on time travel to debug and replay</li>
</ul></div>
</div>
<p class="lede">Both are open source, both run any major model, and both interoperate over MCP.</p>

<!--
This is the slide most people will photograph, so be balanced. Neither is a bad choice in 2026. The deciding factors are usually ecosystem and team skills, not features: if you are on Google Cloud with Java services, ADK is natural; if your team already lives in LangSmith, LangGraph is natural. ADK can also be used without Google Cloud: it runs anywhere Python runs, and with non-Gemini models. A2A means you don’t have to pick just one: an ADK agent can call a LangGraph agent exposed over A2A.
-->

---
routeAlias: others
---

# Other frameworks, in one line each

<div class="others">
<div class="orow"><p class="oname">OpenAI Agents SDK</p><p class="odesc">Lightweight agents with handoffs, guardrails and tracing</p></div>
<div class="orow"><p class="oname">CrewAI</p><p class="odesc">Role-based crews of agents, plus event-driven Flows</p></div>
<div class="orow"><p class="oname">Microsoft Agent Framework</p><p class="odesc">Successor to AutoGen and Semantic Kernel, for .NET and Python</p></div>
<div class="orow"><p class="oname">Pydantic AI</p><p class="odesc">Type-safe agents in the Pydantic style, with graph support</p></div>
</div>

<!--
Keep this to a minute. The point is that the concepts in this talk transfer: every one of these has a loop, tools, some notion of state, and a story for multi-agent work. Verify current status of each before presenting; this space moves monthly.
-->

---
routeAlias: demo
---

# Triage a support ticket, both ways

<div class="flow">
<div class="node dk">Ticket</div><div class="arr"></div>
<div class="node dk acc">Classify<br>(LLM)</div><div class="arr"></div>
<div class="node dk">Route<br>(code)</div><div class="arr"></div>
<div class="node dk acc">Draft reply<br>(LLM)</div><div class="arr"></div>
<div class="node dk">Human<br>approval</div>
</div>
<ol class="lst dkl">
<li>Run the ADK workflow in adk web and follow the event trace</li>
<li>Pause at approval, then resume with a reply</li>
<li>Run the same flow in LangGraph Studio and compare the state view</li>
</ol>

<!--
Six minutes. Prepare a recorded fallback in case of network problems. Point 1: in the ADK dev UI, click through the events. Show the model call, the route event and the state_delta. This makes the Events concept concrete. Point 2: trigger the RequestInput pause, show that the session is waiting, then reply. Point 3: same flow in LangGraph Studio; highlight that you see the whole typed state at each step, rather than an event list. [Add repo link for the demo code.]
-->

---
routeAlias: prod
---

# Evaluate, observe, deploy

<div class="cards3">
<div class="card"><h3>Evaluate</h3><p class="cbody">adk eval runs eval sets. Check the trajectory (which tools, in what order) and the final response. Simulate users for multi-turn tests.</p></div>
<div class="card"><h3>Observe</h3><p class="cbody">OpenTelemetry tracing out of the box. Plugins add logging and metrics. Export to Cloud Trace or any OTel backend.</p></div>
<div class="card"><h3>Deploy</h3><p class="cbody">adk deploy to Cloud Run or Docker, GKE, or Agent Runtime on Gemini Enterprise Agent Platform.</p></div>
</div>
<p class="small">Agent Runtime was formerly called Vertex AI Agent Engine</p>

<!--
Evaluation is where ADK’s batteries-included principle pays off. Trajectory evaluation checks that the agent took the right steps, not just that the final text looks right. That is how you catch an agent that got the right answer by luck. Observability: ADK emits OpenTelemetry spans, so it works with whatever tracing backend you already use. Deployment: ‘adk deploy cloud_run’ is one command. Agent Runtime is Google’s managed option, with managed sessions and memory.
-->

---
routeAlias: migrate
---

# Heads-up if you start from a tutorial

<div class="cards2">
<div class="card"><h3>1.x orchestration classes</h3><p class="cbody">SequentialAgent, ParallelAgent and LoopAgent still explain the ideas. New code uses Workflow.</p></div>
<div class="card"><h3>Storage</h3><p class="cbody">2.0 session storage is not compatible with 1.x databases. Back up and migrate separately.</p></div>
<div class="card"><h3>Python 3.11+</h3><p class="cbody">ADK 2.x requires Python 3.11 or later.</p></div>
<div class="card"><h3>Custom agents</h3><p class="cbody">Agents subclass BaseNode. Yield events, use callbacks, and let exceptions propagate.</p></div>
</div>

<!--
Practical warnings, because most search results still show 1.x. If you inherit a 1.x codebase, the storage incompatibility is the one that bites: plan the migration, don’t just bump the version. Let exceptions propagate so retries and human-in-the-loop pauses work.
-->

---
routeAlias: takeaways
---

# Three things to remember

<div class="tk">
<div class="tkrow"><p class="tknum">1</p><p class="tktxt">Events and state are the mental model. Everything else is built on them.</p></div>
<div class="tkrow"><p class="tknum">2</p><p class="tktxt">Choose your point between agentic and deterministic, task by task.</p></div>
<div class="tkrow"><p class="tknum">3</p><p class="tktxt">Choose a framework by ecosystem and how much control you need, not by old headlines.</p></div>
</div>

<!--
Slow down here. Read each point, pause. Then go to Q&A.
-->

---
layout: center
routeAlias: qa
---

# Questions?

<div class="srcs">
<p class="small dkl">ADK docs: adk.dev</p>
<p class="small dkl">Why we built ADK 2.0: developers.googleblog.com</p>
<p class="small dkl">LangGraph changelog: docs.langchain.com</p>
<p class="small dkl">[Demo repo link]</p>
</div>

<!--
Sources used for this deck (checked Dec 8, 2026): adk.dev/2.0 and adk.dev/graphs (routes, human input, dynamic workflows); developers.googleblog.com/en/why-we-built-adk-20; pypi.org/project/google-adk; docs.langchain.com/oss/python/releases/changelog.
-->

