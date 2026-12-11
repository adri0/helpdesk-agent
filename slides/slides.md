---
theme: none
title: "Google ADK: Principles, Concepts and LangGraph"
info: |
  A 45-minute developer talk on Google's Agent Development Kit (ADK) 2.x,
  built around the helpdesk agent in this repo (v1/, v2/, v3/ ...).
colorSchema: light
canvasWidth: 1920
aspectRatio: 16/9
transition: fade
lineNumbers: false
fonts:
  sans: Inter
  serif: Space Grotesk
  mono: JetBrains Mono
  weights: '300,400,500,600,700'
class: dark cover
routeAlias: cover
---

<div class="cover-top"><p class="eyebrow">Developer talk · 45 minutes</p></div>
<div class="cover-mid">
<h1>Google ADK</h1>
<p class="cover-sub">Principles, core concepts, and how it compares with LangGraph</p>
</div>
<p class="cover-by">[Speaker name] · [Team] · [Date]</p>

<!--
Welcome. This talk is for people who build with LLMs, from those who have shipped agents to those who have only called a chat API. Goal: by the end you should understand how ADK thinks (events, state, agents and workflows), and be able to judge when you would pick it over LangGraph. Everything here reflects ADK 2.x (2.16 in Python as of early December 2026). Many tutorials online still show 1.x APIs.
-->

---
routeAlias: hook
---

<div class="head"><p class="eyebrow">Why a framework?</p><h2>An agent is a model, some tools and a loop. So why do we need a framework?</h2></div>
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
class: alt
routeAlias: roadmap
---

<div class="head"><p class="eyebrow">Roadmap</p><h2>Where we’re going</h2></div>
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

<div class="head"><p class="eyebrow">Agent basics</p><h2>The core pattern: reason, act, observe, repeat</h2></div>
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

<div class="head"><p class="eyebrow">Agent basics</p><h2>From agentic to deterministic</h2></div>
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
class: dark
routeAlias: what
---

<div class="head"><p class="eyebrow">What ADK is</p><h2>Google’s open-source, code-first framework for building, evaluating and deploying agents</h2></div>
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

<div class="head"><p class="eyebrow">Design principles</p><h2>Six ideas that shape ADK</h2></div>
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

<div class="head"><p class="eyebrow">Core concepts · Agent</p><h2>An agent is an instruction, a model, tools and an output</h2></div>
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

<div class="head"><p class="eyebrow">Core concepts · Tools</p><h2>Any Python function can be a tool: the docstring becomes the schema</h2></div>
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
class: dark
routeAlias: events
---

<div class="head"><p class="eyebrow">Core concepts · Runner and Events</p><h2>The Runner turns the loop into a stream of Events</h2></div>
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
routeAlias: state
---

<div class="head"><p class="eyebrow">Core concepts · Session, State, Memory, Artifacts</p><h2>Four kinds of context, each with a pluggable service</h2></div>
<div class="cards4">
<div class="card"><h3>Session</h3><p class="cbody">One conversation and its event log</p></div>
<div class="card"><h3>State</h3><p class="cbody">A key-value scratchpad, scoped by prefix</p></div>
<div class="card"><h3>Memory</h3><p class="cbody">Knowledge searched across sessions</p></div>
<div class="card"><h3>Artifacts</h3><p class="cbody">Files and binary blobs, versioned</p></div>
</div>
<table class="tbl">
<thead>
<tr><th style="width:22%">State key prefix</th><th style="width:78%">Scope</th></tr>
</thead>
<tbody>
<tr><td>no prefix</td><td>This session only</td></tr>
<tr><td>user:</td><td>All sessions of the same user</td></tr>
<tr><td>app:</td><td>All users of the app</td></tr>
<tr><td>temp:</td><td>This invocation only, never persisted</td></tr>
</tbody>
</table>
<p class="small">Services: in-memory for dev, database for self-hosted, Google Cloud for managed</p>

<!--
Four distinct concepts that people often blur together. Session: one conversation thread. State: small structured values the agents read and write, like category or user preferences; the prefix sets its scope. Memory: long-term knowledge you search, across sessions, like ‘what did this customer complain about last month’. Artifacts: files, like an uploaded PDF or a generated image. Each is backed by a service interface: in-memory for local dev, a database implementation, or Google Cloud managed services. Swapping is a one-line change. Migration caveat: ADK 2.0 storage is not compatible with 1.x databases.
-->

---
routeAlias: callbacks
---

<div class="head"><p class="eyebrow">Core concepts · Callbacks and Plugins</p><h2>Hooks before and after every agent, model and tool call</h2></div>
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

<div class="head"><p class="eyebrow">Core concepts · Multi-agent, approach 1</p><h2>Collaboration: a coordinator delegates to specialists</h2></div>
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
class: dark
routeAlias: workflow
---

<div class="head"><p class="eyebrow">Core concepts · Multi-agent, approach 2 (new in 2.0)</p><h2>Workflows: an explicit graph of nodes and routes</h2></div>
<div class="two">
<div class="col">
<p class="pt"><b>Nodes</b>: agents, tools or plain functions</p>
<p class="pt"><b>Edges</b>: tuples, read left to right</p>
<p class="pt"><b>Routes</b>: a node returns Event(route=…) and the graph picks the next node</p>
<p class="pt"><b>LLMs only where judgment is needed</b></p>
</div>

```python
from google.adk import Agent, Event, Workflow

classify = Agent(name="classify", ...)

def route(node_input: str):
    if "billing" in node_input:
        return Event(route="BILLING")
    return Event(route="OTHER")

root_agent = Workflow(
    name="triage",
    edges=[
        ("START", classify, route),
        (route, {"BILLING": draft_refund,
                 "OTHER": escalate}),
    ],
)
```

</div>

<!--
This is the ADK 2.0 Workflow Runtime, and it changes how we compare ADK with other frameworks. A Workflow is a graph. Nodes can be agents, tools or ordinary functions. Edges are tuples: (‘START’, classify, route) means start, then classify, then route. A routing node returns an Event with a route value, and the dict maps route values to next nodes. There is also DEFAULT_ROUTE for a fallback. The output of one node becomes node_input of the next. Why it matters: routing is evaluated by code, not by the model. Google’s own post argues this reduces token cost and latency, and limits damage from prompt injection, because the model cannot choose to skip a step. Note that a Workflow is assigned to root_agent: it is a drop-in replacement wherever an agent goes.
-->

---
routeAlias: graphs
---

<div class="head"><p class="eyebrow">Core concepts · Workflow patterns</p><h2>Fan-out, fan-in and loops are just edges</h2></div>
<div class="twoeq">
<div class="col"><h3>Parallel branches</h3>

```python
join = JoinNode(name="join")

edges=[
    ("START", check_fraud, join),
    ("START", check_stock, join),
    ("START", check_credit, join),
    (join, decide),
]
```

</div>
<div class="col"><h3>Loop with a back-edge</h3>

```python
edges=[
    ("START", draft, review),
    (review, {
        "RETRY": draft,  # back-edge
        "DONE": publish,
    }),
]
```

</div>
</div>
<p class="lede">Also built in: retries with RetryConfig, durable state, and whole workflows nested as nodes.</p>

<!--
Several edges from START create parallel branches. A JoinNode waits for all its predecessors and passes their outputs on together. A loop is a routed back-edge. The docs note that cycles must contain at least one routed edge and are not bounded automatically, so make sure the exit condition eventually holds. If you’ve seen 1.x tutorials with SequentialAgent, ParallelAgent and LoopAgent, these edges are how 2.0 expresses the same ideas. The old classes help explain the concepts, but new code should use Workflow. Retries: let exceptions propagate so RetryConfig can apply; don’t swallow them.
-->

---
routeAlias: dynamic
---

<div class="head"><p class="eyebrow">Core concepts · Dynamic workflows</p><h2>When the graph gets unwieldy, write the control flow in Python</h2></div>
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
routeAlias: hitl
---

<div class="head"><p class="eyebrow">Core concepts · Human in the loop</p><h2>Any node can pause the graph and wait for a person</h2></div>
<div class="two">
<div class="col">
<p class="pt"><b>yield RequestInput</b> pauses the workflow</p>
<p class="pt"><b>Durable wait</b>: minutes or days, state is kept</p>
<p class="pt"><b>The reply</b> becomes the next node’s input</p>
<p class="pt"><b>response_schema</b> for structured answers</p>
<p class="small">Don’t catch BaseException: it traps the pause</p>
</div>

```python
from google.adk import Workflow
from google.adk.events import RequestInput

def approve(node_input: str):
    yield RequestInput(
        message=f"Send this reply? {node_input}",
    )

def send(node_input):
    ...  # act on the approval

root_agent = Workflow(
    name="approval",
    edges=[("START", draft_reply,
            approve, send)],
)
```

</div>

<!--
Human-in-the-loop is a first-class feature in 2.0. A node yields RequestInput, the workflow pauses, and the state is persisted. When the person replies, even days later, execution resumes and the reply flows into the next node. RequestInput accepts a payload and a response_schema for structured replies; note the schema validates but does not reformat the reply. For single risky tool calls there is also tool confirmation, which asks before a tool runs. Gotcha from the migration guide: a pause is implemented as an exception (NodeInterruptedError). If your code catches BaseException, you will swallow the pause.
-->

---
class: dark
routeAlias: bigpic
---

<div class="head"><p class="eyebrow">Core concepts · Putting it together</p><h2>One picture of ADK</h2></div>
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
class: dark
routeAlias: versions
---

<div class="head"><p class="eyebrow">Core concepts · One agent, step by step</p><h2>The same agent.py, from v1 to v3</h2></div>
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
````

</div>

<!--
Recap of how far the agent has come, one click per version. v1: one instruction, one tool. v2: the help-article MCP toolset joins lookup_order in the same tools list, the card-number guardrail is a before_model_callback, and the tool-audit plugin is registered once on the App. v3: the coordinator has no tools of its own; billing and tech specialists do the work as sub_agents. These are trimmed copies of v1/, v2/ and v3/helpdesk/agent.py in the repo (docstrings and imports left out): update them here if the code changes.
-->

---
class: alt
routeAlias: thennow
---

<div class="head"><p class="eyebrow">ADK vs LangGraph</p><h2>The old headline was agents versus graphs. Both now do both.</h2></div>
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

<div class="head"><p class="eyebrow">ADK vs LangGraph</p><h2>The same triage flow, both ways</h2></div>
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

<div class="head"><p class="eyebrow">ADK vs LangGraph</p><h2>Side by side</h2></div>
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

<div class="head"><p class="eyebrow">ADK vs LangGraph</p><h2>Where each one fits</h2></div>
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
class: alt
routeAlias: others
---

<div class="head"><p class="eyebrow">The wider landscape</p><h2>Other frameworks, in one line each</h2></div>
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
class: dark
routeAlias: demo
---

<div class="head"><p class="eyebrow">Live demo</p><h2>Triage a support ticket, both ways</h2></div>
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

<div class="head"><p class="eyebrow">Going to production</p><h2>Evaluate, observe, deploy</h2></div>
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

<div class="head"><p class="eyebrow">Going to production</p><h2>Heads-up if you start from a tutorial</h2></div>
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
class: accent
routeAlias: takeaways
---

<div class="head"><p class="eyebrow">Takeaways</p><h2>Three things to remember</h2></div>
<div class="tk">
<div class="tkrow"><p class="tknum">1</p><p class="tktxt">Events and state are the mental model. Everything else is built on them.</p></div>
<div class="tkrow"><p class="tknum">2</p><p class="tktxt">Choose your point between agentic and deterministic, task by task.</p></div>
<div class="tkrow"><p class="tknum">3</p><p class="tktxt">Choose a framework by ecosystem and how much control you need, not by old headlines.</p></div>
</div>

<!--
Slow down here. Read each point, pause. Then go to Q&A.
-->

---
class: dark
routeAlias: qa
---

<div class="head"><p class="eyebrow">Thank you</p><h1>Questions?</h1></div>
<div class="srcs">
<p class="small dkl">ADK docs: adk.dev</p>
<p class="small dkl">Why we built ADK 2.0: developers.googleblog.com</p>
<p class="small dkl">LangGraph changelog: docs.langchain.com</p>
<p class="small dkl">[Demo repo link]</p>
</div>

<!--
Sources used for this deck (checked Dec 8, 2026): adk.dev/2.0 and adk.dev/graphs (routes, human input, dynamic workflows); developers.googleblog.com/en/why-we-built-adk-20; pypi.org/project/google-adk; docs.langchain.com/oss/python/releases/changelog.
-->

