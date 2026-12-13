---
theme: default
title: "Google's Agent Development Kit approach to building agents"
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

# Google's Agent Development Kit approach to building agents

One helpdesk agent, built step by step with ADK 2.x

<div class="cover-by">[Speaker name] · [Team] · [Date]</div>

<!--
Welcome. This talk is for people who build with LLMs, from those who have shipped agents to those who have only called a chat API. Goal: by the end you should understand how ADK thinks (events, state, agents and workflows), and know where it fits among agent frameworks. Everything here reflects ADK 2.x (2.16 in Python as of early December 2026). Many tutorials online still show 1.x APIs.
-->

---
routeAlias: hook
---

# What is an agent?

<p class="lede">Software that can decide and take action. Not necessarily an LLM, and not necessarily a chatbot.</p>

<table class="tbl">
<thead>
<tr><th style="width:46%">An agent should be able to…</th><th style="width:54%">So it needs</th></tr>
</thead>
<tbody>
<tr><td>Take action</td><td><b>Tools</b></td></tr>
<tr><td>Remember things from past interactions</td><td><b>State</b> and memory</td></tr>
<tr><td>Behave reliably</td><td><b>Determinism</b> where it matters: predictable, observable actions</td></tr>
<tr><td>Be checked before it ships</td><td><b>Evaluation</b></td></tr>
<tr><td>Run for real users</td><td><b>Deployment</b></td></tr>
</tbody>
</table>

<p class="small" style="margin-top:0.8rem !important">A model, some tools and a loop is a demo. This list is why we need a framework.</p>

<!--
Start with a definition that isn't tied to today's hype. An agent is software that can decide and take action. Deciding means choosing the next step from what it observes rather than running a fixed script; acting means changing something outside itself. That idea is older than LLMs: a thermostat or a trading bot is an agent in this sense, and neither is a chatbot. In this talk, the deciding is done by an LLM. Then go down the list of what a useful agent must be able to do, and what each one needs. Taking action needs tools. Remembering past interactions needs state and memory. Reliability needs determinism where it matters: actions that are predictable and observable, so you can see which step went wrong. It has to be evaluated before it ships, and deployed so it can run for real users. Provocation for the room: you can write an agent in 30 lines of Python, a loop, a model call and a dict of tools. That's a demo. Everything on this list is what a framework is really for, and each row comes back as a section of this talk.
-->

---
routeAlias: roadmap
---

# Where we’re going

<div class="road">
<div class="rrow"><p class="rnum">01</p><p class="rtxt">Anatomy of an ADK agent</p><p class="rmin">8 min</p></div>
<div class="rrow"><p class="rnum">02</p><p class="rtxt">Giving the agent capabilities: tools, MCP, callbacks</p><p class="rmin">4 min</p></div>
<div class="rrow"><p class="rnum">03</p><p class="rtxt">Composing agents: with an LLM, and with code</p><p class="rmin">9 min</p></div>
<div class="rrow"><p class="rnum">04</p><p class="rtxt">State and memory</p><p class="rmin">3 min</p></div>
<div class="rrow"><p class="rnum">05</p><p class="rtxt">Demo: the agent running</p><p class="rmin">4 min</p></div>
<div class="rrow"><p class="rnum">06</p><p class="rtxt">Going to production</p><p class="rmin">2 min</p></div>
<div class="rrow"><p class="rnum">07</p><p class="rtxt">Takeaways and Q&amp;A</p><p class="rmin">1 min</p></div>
</div>

<!--
Seven parts, after this short intro. We build one helpdesk agent step by step: first one agent, then tools and callbacks, then a team of agents and a workflow, then memory. Sections 1 and 3 are the core of the talk. Then a demo, a word on production, and three takeaways. Questions are welcome at any point, but I’ll keep a short Q&A at the end as well.
-->

---
routeAlias: loop
---

# The foundation of modern agents: reasoning and acting

<div class="flow">
<div class="node">User goal</div><div class="arr"></div>
<div class="node llm">Reason:<br>what next?</div><div class="arr"></div>
<div class="node">Act:<br>call a tool</div><div class="arr"></div>
<div class="node">Observe<br>the result</div>
</div>
<p class="loopnote">↺ Repeat until the model decides it can answer</p>

<div class="twoeq" style="margin-top:1rem">
<p class="pt"><b>One-shot LLM calls</b> are an inefficient way to reach a goal: the model can’t check anything or correct itself</p>
<p class="pt"><b>In Claude or ChatGPT</b> this loop is already built in. In your own application, you build it, or a framework does</p>
</div>

<p class="small" style="margin-top:0.8rem !important">Yao et al., “ReAct: Synergizing Reasoning and Acting in Language Models”, ICLR 2023 (arXiv 2210.03629)</p>

<!--
This is the ReAct pattern, from the paper "ReAct: Synergizing Reasoning and Acting in Language Models" by Yao and colleagues. The model reasons about what to do next, acts by calling a tool, observes the result, and repeats until it can answer. The point of the paper: interleaving reasoning with actions works much better than either alone. A single one-shot call to an LLM is not an efficient way to reach a goal: the model has to get everything right in one go, with no way to look anything up or correct itself. When you use Claude or ChatGPT, this reasoning-and-acting loop is already built in, so it's easy to forget it's there. In your own application, you have to build it, or use a framework that does. For the less experienced: a "tool" is just a function the model is allowed to call, described by a name, a description and a JSON schema for its arguments. Key point: in this loop, the model is in control of the flow. That is powerful, and also the source of most production problems.
-->

---
routeAlias: spectrum
---

# Prioritising determinism

<p class="lede">If a step can be deterministic, it should be. Use an LLM only where judgment is needed.</p>

<div class="cards4" style="margin-top:1rem">
<div class="card"><h3>Predictability</h3><p class="cbody">The same input gives the same result, every time</p></div>
<div class="card"><h3>Observability</h3><p class="cbody">Every step can be traced, logged and explained</p></div>
<div class="card"><h3>Security</h3><p class="cbody">Rules can't be talked around by a prompt</p></div>
<div class="card"><h3>Lower latency and cost</h3><p class="cbody">No model call, no tokens, no waiting</p></div>
</div>
<p class="small" style="margin-top:0.4rem !important">What standard code gives you, and an LLM doesn't</p>

<div class="spec" style="margin-top:1.4rem">
<div class="specbar"></div>
<div class="speclabels"><p class="small">The model decides the next step: one agent + tools, coordinator + sub-agents</p><p class="small">Your code decides: graph workflow, plain code</p></div>
</div>

<!--
The design principle behind the rest of the talk: if a step can be deterministic, it should be. Standard code gives you four things an LLM can't: predictability, because the same input gives the same result; observability, because every step can be traced and explained; security, because a rule in code can't be talked around by a clever prompt; and lower latency and cost, because there's no model call. So use an LLM only for the steps that really need judgment, like understanding a free-text message, and put everything else in code. Checking whether an order can still be cancelled doesn't need a model. The bar at the bottom is the spectrum: on the left the model decides the next step, on the right your code does. Real systems mix both, step by step, and ADK 2.0 covers the whole range natively. We'll see exactly this in v4: the LLMs route, and a workflow in code applies the cancellation policy.
-->

---
routeAlias: what
---

# ADK’s goal: a framework for orchestrating LLM agents

<div class="twoeq">
<div class="col">
<p class="pt"><b>Open source and code-first</b>: Google’s framework for building, evaluating and deploying agents</p>
<p class="pt"><b>Does the same job</b> as popular frameworks such as LangChain and LangGraph</p>
<p class="pt"><b>But more opinionated</b>, at a higher level of abstraction: agents, workflows, sessions and deployment come with defaults</p>
</div>
<div class="stats" style="grid-template-columns:1fr;gap:1rem;margin-top:0">
<div class="stat"><p class="big">2.0</p><p class="statl">Workflow Runtime: GA in Python May 19, Go June 30, TypeScript Aug 21, 2026</p></div>
<div class="stat"><p class="big">2.16</p><p class="statl">Latest Python release, Dec 3, 2026. Also Java, Kotlin, Go and TypeScript</p></div>
</div>
</div>

<!--
ADK, the Agent Development Kit, is Google's open-source framework for orchestrating LLM agents: building them, evaluating them and deploying them. Functionally it does the same job as other popular frameworks such as LangChain and LangGraph: you can build the same agents with either. The difference is that ADK is more opinionated and sits at a higher level of abstraction: it gives you agents, workflows, sessions, memory, evaluation and deployment with defaults, where LangGraph gives you lower-level building blocks to assemble yourself. Choose by ecosystem and how much control you need. It is the same framework Google uses for agents in its own products, Apache 2.0 licensed. The 2.0 release is the big one for this talk: it replaced the 1.x hierarchical executor with a graph-based Workflow Runtime. Release cadence is fast, about every two weeks. Check pypi.org/project/google-adk for the current version before presenting.
-->

---
routeAlias: intro-agent
---

# An LlmAgent is an LLM-and-tools loop with one clear responsibility

<div class="flow">
<div class="node">Instruction<br>model · tools</div><div class="arr"></div>
<div class="node llm">Reason</div><div class="arr"></div>
<div class="node">Act with<br>a tool</div><div class="arr"></div>
<div class="node">Observe</div><div class="arr"></div>
<div class="node acc">Events<br>and state</div>
</div>
<p class="loopnote">↺ Repeat until a final answer, or a hand-off</p>

<div class="cards3">
<div class="card"><h3>Loop</h3><p class="cbody">Call the model, run the tools it asks for, feed the results back, repeat.</p></div>
<div class="card"><h3>One clear responsibility</h3><p class="cbody">A single role, such as “handle billing questions”. Not a single request.</p></div>
<div class="card"><h3>Not self-contained</h3><p class="cbody">The Runner drives the loop. The agent reads shared state and writes events others can see.</p></div>
</div>

<!--
This is the loop from the agent basics slide, packaged as a reusable component. An agent is an instruction, a model and some tools, and it loops: reason, act with a tool, observe the result, until the model gives a final answer or hands off to another agent. Everything it does lands in events and state. "Single goal" is a design guideline, not something ADK enforces: nothing stops you from writing one agent with a broad instruction. "One clear responsibility" is the more accurate phrase: a support agent with one role can still handle many different requests. And an agent is not self-contained: the Runner drives the loop, and the agent works on shared session state and writes events that other agents can see.
-->

---
routeAlias: intro-blocks
---

# ADK treats agents as composable software components

<table class="tbl">
<thead>
<tr><th style="width:26%">Block</th><th style="width:74%">Role</th></tr>
</thead>
<tbody>
<tr><td><b>Agent</b></td><td>One model, one instruction, a few tools. A single role.</td></tr>
<tr><td><b>Tools</b></td><td>What an agent can do: functions, MCP servers, APIs, or other agents (AgentTool)</td></tr>
<tr><td><b>Workflow</b> (2.0)</td><td>Control flow that code decides: sequence, routing, fan-out, loops, human approval</td></tr>
<tr><td><b>Runner + Events</b></td><td>The engine. Every model call, tool call and state change is an event in a log.</td></tr>
<tr><td><b>Session / State / Memory</b></td><td>Where context lives, kept apart from the agents</td></tr>
</tbody>
</table>

<p class="lede">Small and specialised where it helps, wired together by an LLM where judgment is needed and by code where it isn’t.</p>

<!--
Five building blocks, each with one job. Agents are the units of judgment. Tools are what they can do, and another agent can be a tool. Workflows, new in 2.0, are control flow that code decides; agents and functions are nodes in them. The Runner is the engine, and everything it does is an event in a log. Session, state and memory hold the context, separately from the agents, so agents stay small and reusable. Each of these comes back in the sections that follow, as we build the helpdesk agent.
-->

---
routeAlias: intro-compose
---

# Why small, composable agents, and when to stop splitting

<div class="twoeq">
<div class="col">
<p class="pt"><b>Narrow agents behave better</b>: a short instruction with 3 tools beats a long prompt with 20</p>
<p class="pt"><b>Agentic or deterministic, step by step</b>: the LLM decides where judgment is needed, a workflow fixes the rest</p>
<p class="pt"><b>Easy to debug and evaluate</b>: every step is an event, and each piece can be tested alone</p>
<p class="pt"><b>Reusable</b>: one agent can be a sub-agent, a tool, a workflow node or an A2A service</p>
</div>
<div class="card">
<p class="tag tlg">But</p>
<h3>Every handoff adds latency, loses context, and can pick the wrong agent</h3>
<p class="pt">Start with <b>one agent and good tools</b></p>
<p class="pt"><b>Split</b> when a role has its own job, its own tools, or needs testing alone</p>
<p class="pt">Use a <b>workflow</b> instead of more agents when you know the order of the steps</p>
</div>
</div>

<!--
This answers a common first impression, that ADK wants every agent built from many tiny agents. It encourages composition but doesn't require it; granularity is your call. Left: why composition helps. Narrow agents are more reliable and cheaper. You can choose agentic or deterministic per step. Every step is an event, so you can trace a failure to the exact agent and tool call in adk web, and test each piece on its own. And the same agent can be reused as a sub-agent, a tool, a workflow node or a remote A2A service. Right: the nuance. Each handoff costs latency and context, and the LLM's choice of where to transfer can itself be wrong; we'll see a real loop caused by that in section 3. Rule of thumb: start with one agent and good tools, split when a role earns it, and reach for a workflow when you already know the order of the steps.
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
routeAlias: sample
---

# What we’ll build: a helpdesk for an online shop

<p class="lede">A customer writes in. Our agent works out what they need, then answers, or cancels the order or starts a return once the customer confirms.</p>

<table class="tbl">
<thead>
<tr><th style="width:9%">Version</th><th style="width:47%">What the agent can do</th><th style="width:44%">What it shows</th></tr>
</thead>
<tbody>
<tr><td>v1</td><td>Answer a question about an order</td><td>Agent, Runner, Events, State</td></tr>
<tr><td>v2</td><td>Also answer how-to questions, safely</td><td>Tools, MCP, callbacks, plugins</td></tr>
<tr><td>v3</td><td>Hand questions to billing and tech specialists</td><td>Composing agents with an LLM</td></tr>
<tr><td>v4</td><td>Cancel orders and start returns, with the customer confirming</td><td>Composing with code: a workflow, human in the loop</td></tr>
<tr><td>v5</td><td>Recognise returning customers</td><td>State prefixes, Memory</td></tr>
<tr><td>v6</td><td>Ready to ship: tested, served over A2A, deployed</td><td>Evaluation, A2A, deployment</td></tr>
</tbody>
</table>

<p class="small" style="margin-top:0.6rem !important">Code: github.com/adri0/helpdesk-agent, one folder per version</p>

<!--
Here's what we'll build over the next 35 minutes: one helpdesk agent for an online shop, in six versions. Each section changes the same agent and explains which concept the change shows. v1 answers one question about an order. v2 adds help articles over MCP, a guardrail and a plugin. v3 splits it into a coordinator with billing and tech specialists. v4 lets billing cancel orders and start returns through a workflow, with the customer confirming. v5 remembers returning customers. v6 adds an eval set, an A2A server and the deploy command. Every version runs offline with python trace.py --offline, so you can follow along after the talk.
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
routeAlias: events
---

# One message, four Events

<div class="flow">
<div class="node">Runner</div><div class="arr"></div>
<div class="node llm">model: call<br>lookup_order</div><div class="arr"></div>
<div class="node">tool result</div><div class="arr"></div>
<div class="node llm">model: final<br>answer</div>
</div>

<div class="code-sm">

```text {*|3-4|5-6|7-8|9-11}
USER: Where is my order A-1042?

Event 1 · author=user
  text          Where is my order A-1042?
Event 2 · author=helpdesk
  tool call     lookup_order({"order_id": "A-1042"})
Event 3 · author=helpdesk
  tool result   {"order_id": "A-1042", "status": "shipped", "carrier": "DHL", "eta": "Dec 12", "total_eur": 59.9}
Event 4 · author=helpdesk
  text          Good news: order A-1042 has shipped with DHL and should arrive by Dec 12.
  state_delta   {"last_reply": "Good news: order A-1042 has shipped with DHL and should arrive by Dec 12."}
```

</div>

<p class="lede">Every step is an Event. State changes travel on Events, as <code>state_delta</code>.</p>
<p class="src">v1: python trace.py --offline</p>

<!--
The main message of section 1. One user message produces four Events: the user's message, the model asking for a tool, the tool's result, and the final answer. The model call and the tool call happen in a loop that the Runner drives. output_key turns the final answer into a state_delta on the last Event: state changes always travel on Events like this. The session is the event log plus the state built from it. In adk web, the Events tab shows exactly this list for the same run: the event list is the debugging story, and later the same events and state are what evaluation checks.
-->

---
routeAlias: runner
---

# The Runner drives the loop and yields every Event

<div class="code-sm">

```python {*|1-2|3|5-10}
    sessions = InMemorySessionService()
    runner = Runner(agent=root_agent, app_name="helpdesk", session_service=sessions)
    session = await sessions.create_session(app_name="helpdesk", user_id="customer-1")
    ...
    async for event in runner.run_async(
        user_id="customer-1",
        session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part(text=message)]),
        yield_user_message=True,  # show the user message as Event 1 too
    ):
```

</div>
<p class="src">v1/trace.py</p>

<div class="cards3">
<div class="card"><h3>Runner</h3><p class="cbody">Runs the agent for one message, and saves each Event to the session</p></div>
<div class="card"><h3>Session service</h3><p class="cbody">Keeps sessions: in memory here, a database or Google Cloud in production</p></div>
<div class="card"><h3>Events</h3><p class="cbody">The same stream feeds streaming, tracing, adk web and evaluation</p></div>
</div>

<!--
This is how trace.py runs the agent, and roughly what adk web and adk run do for you. The Runner takes the agent and a session service. Each customer message is one run: run_async yields the Events as they happen and appends them to the session. The in-memory session service is for development; swap in a database or Google Cloud service and the agent code doesn't change. Everything downstream, streaming to a UI, tracing, the dev UI and evaluation, reads the same event stream.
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
Section 1 in one picture, and the map for the rest of the talk. The Runner executes a root, which is either an agent or a workflow. The root calls tools and other agents. Every step emits an Event. Events are persisted by pluggable services: session and state, memory, artifacts. Callbacks and plugins hook into every arrow on this diagram. If people remember one slide from the talk, it should be this one.
-->

---
routeAlias: tools
---

# Any Python function can be a tool: the docstring becomes the schema

<div class="two">
<div class="col">
<p class="pt"><b>Functions</b>: type hints and docstring, written for the model</p>
<p class="pt"><b>Built-in</b>: search, code execution (some Gemini-only)</p>
<p class="pt"><b>OpenAPI</b>: tools generated from a spec</p>
<p class="pt"><b>McpToolset</b>: any MCP server</p>
<p class="pt"><b>AgentTool</b>: another agent, called like a function</p>
</div>

<div class="col">

```python {*|1|2-10}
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
```

<p class="src">v1/helpdesk/tools.py</p>
</div>

</div>

<!--
Section 2: giving the agent capabilities. Recap from v1: ADK reads the function name, the type hints and the docstring, and builds the JSON schema the model sees. So the docstring is a prompt: write it for the model. The other tool sources share one interface, so the agent doesn't care where a tool comes from: built-in tools like search and code execution, some of them Gemini-only; tools generated from an OpenAPI spec; any MCP server through McpToolset, which is next; and AgentTool, which wraps a whole agent so another agent can call it like a function. AgentTool comes back in section 3.
-->

---
routeAlias: mcp
---

# An MCP server plugs in like any other tool

<div class="code-sm">

```python {*|1-9|11}
# The help-article knowledge base, as a local MCP server started over stdio.
help_articles = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=[str(Path(__file__).parent / "help_articles_mcp.py")],
        ),
    ),
)
...
    tools=[lookup_order, help_articles],
```

</div>
<p class="src">v2/helpdesk/tools.py and agent.py</p>

<p class="pt">The server is a tiny local script that the agent starts over stdio: nothing is hosted</p>
<p class="pt">A remote server only changes the connection params</p>
<p class="pt">The agent then uses <b>search_help_articles</b> exactly like <b>lookup_order</b></p>

<!--
In ADK, an MCP server's tools plug in through McpToolset. help_articles is a toolset that starts a tiny local MCP server, help_articles_mcp.py, over stdio, and exposes its search_help_articles tool. Nothing is hosted; a remote server would only change the connection params. The change to agent.py is one line: help_articles joins lookup_order in the tools list. How to write an MCP server is not covered here; help_articles_mcp.py is in the repo for anyone curious. Note: ADK 2.16 installs MCP 2.x, where FastMCP is renamed MCPServer; many tutorials still show the 1.x name.
-->

---
routeAlias: mcp-trace
---

# Same shape as lookup_order: a tool call, then a result

<div class="code-sm">

```text {*|4-6|7-8|9-10}
USER: How do I change my delivery address?
Event 1 · author=user
  text          How do I change my delivery address?
Event 2 · author=helpdesk
  tool call     search_help_articles({"query": "How do I change my delivery address?"})
  [tool_audit] helpdesk → search_help_articles({"query": ...})
Event 3 · author=helpdesk
  tool result   {"content": [{"type": "text", "text": "{\n  \"title\": \"Changing your delivery address\", ...
Event 4 · author=helpdesk
  text          You can change the address until the order ships: open My orders, pick the order and choose Edit address.
```

</div>
<p class="src">v2: python trace.py --offline</p>

<p class="lede">The agent doesn’t care where a tool comes from. The MCP result is text, which the model reads like any other result.</p>

<!--
The trace for "How do I change my delivery address?". It's the same shape as the lookup_order trace from section 1: a tool call Event, then a tool result Event, then the answer. The MCP result comes back as MCP content, text, which the model reads like any other tool result. The [tool_audit] line comes from the plugin on the next slide.
-->

---
routeAlias: callbacks
---

# Callbacks: code around every model and tool call

<div class="two widecode">
<div class="col">
<p class="pt"><b>Return None</b> to continue normally</p>
<p class="pt"><b>Return a value</b> to skip the call and use it instead</p>
<p class="pt">“Please charge my card 4111 …”: one reply Event, <b>no model call</b></p>
<p class="pt"><b>Plugins</b>: the same hooks, registered once on the App for every agent</p>
</div>

<div class="col code-sm">

```python {*|1-3|5-6|8-18|20|22}
def block_card_numbers(
    callback_context: CallbackContext, llm_request: LlmRequest
) -> LlmResponse | None:
    ...
    if not looks_like_card_number(text):
        return None
    ...
    return LlmResponse(
        content=types.Content(
            role="model",
            parts=[
                types.Part(
                    text="For your security, please don't send card numbers here. "
                    "I can help with your order using just the order number."
                )
            ],
        )
    )
...
    before_model_callback=block_card_numbers,
...
app = App(name="helpdesk", root_agent=root_agent, plugins=[ToolAuditPlugin()])
```

<p class="src">v2/helpdesk/guardrails.py and agent.py</p>
</div>

</div>

<!--
Six hooks: before and after agent, model and tool. The contract is simple: return None and execution continues; return an object and ADK uses it instead of making the call. v2's block_card_numbers is a before_model_callback. It checks the customer's message with a regex and a Luhn check; if there's no card number it returns None and the model call goes ahead. If there is, it returns its own LlmResponse, so the model is never called and the card number never reaches it. In the trace for "Please charge my card 4111 …" there is one reply Event and no tool call. Plugins have the same hooks but are registered once on the App, for every agent: v2's ToolAuditPlugin prints a [tool_audit] line for every tool call, which is the line we saw in the last trace. 4111 1111 1111 1111 is a standard test card number.
-->

---
routeAlias: collab
---

# v3: a coordinator hands questions to specialists

<div class="two widecode">
<div class="col">
<p class="pt"><b>helpdesk</b> becomes a coordinator with no tools of its own</p>
<p class="pt"><b>billing</b> gets lookup_order, <b>tech</b> gets the help articles</p>
<p class="pt">The <b>description</b> lines are routing prompts</p>
<p class="pt"><b>sub_agents</b>: the specialist takes over. <b>AgentTool</b>: it is called like a function</p>
</div>

<div class="col code-sm">

```python {*|1-3,10-12|5,14-17|7-8|19}
def make_billing() -> Agent:
    return Agent(
        name="billing",
        ...
        description="Orders, delivery status, charges, payments and refunds.",
        ...
        disallow_transfer_to_parent=True,
        tools=[lookup_order],
...
def make_tech() -> Agent:
    return Agent(
        name="tech",
        model=MODEL,
        description=(
            "How-to questions about using the shop: accounts, passwords, "
            "delivery addresses, returns."
        ),
...
        sub_agents=[make_billing(), make_tech()],
```

<p class="src">v3/helpdesk/specialists.py and agent.py</p>
</div>

</div>

<!--
Section 3: composing agents. In v3, helpdesk becomes a coordinator with no tools of its own. billing gets lookup_order, and tech gets the help articles over MCP. Each specialist is built by a function, because an agent can have only one parent. The coordinator's model picks a specialist by reading each one's description, so descriptions are routing prompts: a vague one sends messages to the wrong place. sub_agents=[make_billing(), make_tech()] wires them in: the coordinator's model transfers control and the specialist takes over the conversation. The alternative is tools=[AgentTool(...)]: the coordinator calls the specialist like a function and gets the answer back. We'll compare the two in a moment.

LLM routing can loop. With real Gemini, "How to check the product catalog?" bounced between helpdesk and tech until the rate limit hit: tech had no article and no fallback answer, so it transferred the question back, and helpdesk was told never to answer itself, so it sent it straight back. The fix, in v3 to v5: give every agent a way to finish (tech says it has no article and suggests contacting support; helpdesk may answer briefly when no specialist fits, or one sent the question back) and set disallow_transfer_to_parent=True on the specialists. Lesson: every agent in a transfer tree needs an exit.
-->

---
routeAlias: transfer
---

# Under the hood, a transfer is just a tool call

<div class="twoeq wideleft">
<div class="col code-sm">
<h3>What <code>tech</code>'s model sees</h3>

```text {*|1-3|5-9|11}
You are an agent. Your internal name is "tech".
The description about you is "How-to questions about
using the shop: accounts, passwords, delivery ...".

You have a list of other agents to transfer to:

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
<p class="pt"><b>Opt out</b>: disallow_transfer_to_parent, disallow_transfer_to_peers. v3 sets the first on both specialists, so <code>helpdesk</code> is not listed</p>
<p class="pt"><b>AgentTool</b> adds none of this: the specialist is a plain tool with one <code>request</code> argument</p>
</div>
</div>

<p class="lede">Descriptions are routing prompts: they are copied verbatim into other agents' prompts.</p>

<!--
This is what sub_agents actually does. A transfer is not a special mechanism, it is a tool call. For every agent in the tree, ADK adds a transfer_to_agent tool and a generated block in the system prompt: the agent's own name and description, then the name and description of every agent it may transfer to. Those targets are its own sub_agents (tech has none), its parent (helpdesk, unless disallow_transfer_to_parent=True) and its peers (billing, unless disallow_transfer_to_peers=True). So tech can hand a billing question straight to billing: the tree is an LLM-driven graph, not a strict hierarchy. In v3 both specialists set disallow_transfer_to_parent=True, which is why helpdesk is missing from this list: that was part of the fix for the helpdesk and tech loop from the previous slide. Contrast with AgentTool: none of this is added; the specialist becomes a plain function tool whose description is the tool description, with one request argument, and it can't hand off to anyone. Source: ADK 2.16, flows/llm_flows/extensions/_agent_transfer.py.
-->

---
routeAlias: trace-subagents
---

# With sub_agents, control moves to billing

<div class="code-sm">

```text {*|3-4|5-8|9-14}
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

</div>
<p class="src">v3: python trace.py --offline</p>

<p class="lede">The author changes from helpdesk to billing, and billing answers. The next message goes straight to billing.</p>

<!--
The sub_agents trace. helpdesk's model calls transfer_to_agent, the tool from the previous slide, and from Event 4 on the author is billing: control has moved. billing calls lookup_order and answers the customer itself. The next message in the same session goes straight to billing, which is why the card-number guardrail is attached to every agent in v3. Cost: the order question now takes two model calls before lookup_order instead of one.
-->

---
routeAlias: trace-agenttool
---

# With AgentTool, control comes back to helpdesk

<div class="code-sm">

```text {*|3-5|6|7-10}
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

</div>
<p class="src">v3: python trace.py --offline --agent-tool</p>

<p class="lede">billing’s own tool call happens inside the tool: the plugin logs it, but the session’s events don’t show it.</p>

<!--
The same message with AgentTool. helpdesk calls billing like a function, with one request argument, and gets billing's answer back as the tool result. Then helpdesk answers the customer itself. billing's own lookup_order call happens inside the tool: the [tool_audit] plugin sees it, because plugins run for every agent, but it isn't in the session's event log. The next message goes to helpdesk again.
-->

---
routeAlias: compare
---

# sub_agents or AgentTool?

<table class="tbl">
<thead>
<tr><th style="width:26%"></th><th style="width:37%">sub_agents=[billing, tech]</th><th style="width:37%">tools=[AgentTool(billing), …]</th></tr>
</thead>
<tbody>
<tr><td>How it hands off</td><td>Its model calls transfer_to_agent</td><td>Its model calls the specialist like a function</td></tr>
<tr><td>Who answers</td><td>The specialist</td><td>The coordinator, with the specialist’s answer</td></tr>
<tr><td>The event log shows</td><td>Every step of the specialist</td><td>Only the call and its result</td></tr>
<tr><td>Next message goes to</td><td>The specialist that took over</td><td>The coordinator again</td></tr>
<tr><td>Use it when</td><td>A specialist should own the conversation</td><td>You need to combine or check results, or stay in control</td></tr>
</tbody>
</table>

<p class="lede">Either way, the coordinator’s model picks by reading descriptions.</p>

<!--
The comparison from the v3 README. sub_agents: control moves, the specialist answers, the log shows everything it did, and it keeps the conversation. AgentTool: control comes back, the coordinator answers, the log shows only the call and result, and the coordinator handles the next message. Each handoff costs model calls, and ADK hints at context_cache_config with sub_agents, because each transfer swaps the system instruction and tools, so the prompt prefix changes. That cost is the motivation for v4: steps whose order is known move into a workflow.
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

```python {*|4|5-10|13}
change_order = Workflow(
    name="change_order",
    ...
    input_schema=OrderChange,
    edges=[
        ("START", check_order),
        (check_order, {"POSSIBLE": confirm, "NOT_POSSIBLE": report}),
        (confirm, apply_change),
        (apply_change, report),
    ],
)
...
        tools=[lookup_order, change_order],
```

</div>

<p class="src">v4/helpdesk/change_order.py and specialists.py</p>

<!--
This is the whole control flow of v4. change_order is a Workflow in change_order.py, and billing lists it in its tools next to lookup_order. ADK wraps a Workflow in tools as a NodeTool: its input_schema, OrderChange with order_id and action (cancel or return), becomes the tool's arguments, which billing's model fills in. The last node's output, report, is the tool result, and billing writes the reply. Inside: check_order applies the shop's policy by order status (next slide). If it's possible, confirm asks the customer, apply_change calls cancel_order or create_return only on an explicit yes, and report returns the outcome. If not, check_order goes straight to report with the reason.
-->

---
routeAlias: v4-nodes
---

# Nodes are plain functions, and the policy is code

<div class="code-sm">

```python {*|1|2-7|11-12|14-15}
def check_order(ctx: Context, node_input: OrderChange):
    """The shop's policy, in code: what can happen depends on the order status.

    - processing: it can be cancelled, and the refund is automatic
    - delivered within 14 days: a return can be started
    - shipped (in transit), or delivered longer ago: not possible
    """
    order_id = node_input.order_id.strip().upper()
    order = ORDERS.get(order_id)
    ...
    if order["status"] == "processing":
        change = {"action": "cancel", "order_id": order_id, "amount_eur": order["total_eur"]}
    ...
    ctx.state["order_change"] = change  # shared with the nodes after the confirmation
    return Event(route="POSSIBLE", output=change)
```

</div>
<p class="src">v4/helpdesk/change_order.py</p>

<div class="cards3">
<div class="card"><h3>A type hint converts the input</h3><p class="cbody">The tool's arguments arrive as <code>node_input: OrderChange</code></p></div>
<div class="card"><h3>ctx.state for later</h3><p class="cbody">What will happen and the amount, for the nodes after the confirmation</p></div>
<div class="card"><h3>An Event picks the edge</h3><p class="cbody"><code>route</code> picks the next node, <code>output</code> becomes its input</p></div>
</div>

<!--
The code steps live in change_order.py as ordinary functions. check_order receives the tool's arguments; because of the type hint they arrive as an OrderChange. The docstring is the shop's policy, and the body is the same policy in code: a processing order can be cancelled with an immediate refund; an order in transit can't be changed yet; a delivered order can be returned within 14 days; after that the window is closed. The action and the amount are decided here, not by the LLM, and saved in ctx.state for the nodes after the customer's confirmation. It returns an Event whose route picks the edge and whose output becomes the next node's node_input. Sample orders: A-1043 is processing, A-1044 is in transit, A-1042 was delivered 6 days ago.
-->

---
routeAlias: v4-hitl
---

# Human in the loop: the customer confirms

<div class="code-sm">

```python {*|1|2-7|8-14|15}
def confirm(ctx: Context, node_input: dict):
    ...
    if node_input["action"] == "cancel":
        question = (
            f"Order {node_input['order_id']} ({node_input['amount_eur']:.2f} EUR) "
            "hasn't shipped yet. I can cancel it and refund the full amount to "
            "your original payment method. Shall I go ahead? (yes/no)"
        )
    else:
        question = (
            f"Order {node_input['order_id']} was delivered on {node_input['delivered_on']}. "
            "I can start a return: you'll get a prepaid return label, and we "
            f"refund {node_input['amount_eur']:.2f} EUR once the item reaches our "
            "warehouse. Shall I go ahead? (yes/no)"
        )
    yield RequestInput(message=question, payload=node_input)
```

</div>
<p class="src">v4/helpdesk/change_order.py</p>

<p class="lede">The workflow pauses inside billing’s tool call. The customer can only confirm or decline: code already applied the policy and fixed the amount.</p>

<!--
confirm is a generator. It echoes what will happen, a cancellation with an immediate refund or a return with a label and a refund once the item is back, and yields RequestInput. The workflow pauses and the request is stored in the session, even though the workflow is running inside billing's tool call. The customer's answer resumes the same session and becomes this node's output, so apply_change receives "yes" or "no" and acts only on an explicit yes.

Key point: who answers the pause? ADK doesn't decide. Whoever sends the matching FunctionResponse to the session resumes it. Here that's fine, because code already applied the policy and fixed the amount, so the customer can only confirm or decline something that's allowed anyway. If a staff member had to approve instead, the pause would need routing to a back-office tool: notify staff, let them answer in their own app with its own login, and resume the customer's session from there.
-->

---
routeAlias: v4-trace
---

# The pause and the resume, in the trace

<div class="code-sm">

```text {*|1-2|3-5|6-7|10-13|14-17}
Event 3 · node=billing · author=billing
  tool call     change_order({"order_id": "A-1043", "action": "cancel"})
Event 4 · node=check_order · author=change_order
  route         POSSIBLE
  state_delta   {"order_change": {"action": "cancel", "order_id": "A-1043", "amount_eur": 120.0}}
Event 5 · node=confirm · author=change_order
  PAUSED        waiting for the customer to confirm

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
```

</div>
<p class="src">v4: python trace.py --offline --confirm yes</p>

<!--
The cancellation from v4's trace. helpdesk transfers to billing as in v3 (Events 1 and 2, not shown). billing calls change_order; check_order routes POSSIBLE and saves the change in state; confirm pauses. The customer sees the question, "Order A-1043 (120.00 EUR) hasn't shipped yet…", and answers yes. On resume, ADK re-runs billing's tool call (the second [tool_audit] line) and the workflow picks up after confirm: apply_change cancels the order, report's output goes back to billing as the tool result, and billing writes the reply. The pause is durable: progress lives in the session's events. Gotcha: the pause is implemented as an exception, so don't catch BaseException in a node. With --confirm no, apply_change returns kept and nothing changes.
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
These are the five example messages in v4's trace.py --offline. A cancellation for a processing order: the coordinator transfers to billing, billing calls change_order, the customer confirms, the order is cancelled and refunded. A return for an order delivered 6 days ago does the same with a return label; the refund comes once the warehouse gets the item. An order in transit can't be changed yet, so change_order reports NOT_POSSIBLE: the customer is never asked, and billing explains why. An order question goes to billing's lookup_order, exactly as in v3. A card number is refused by the coordinator's before_model_callback before any model sees it. Two layers on purpose: LLMs route, code acts. Beyond this agent, workflows also do fan-out and fan-in with JoinNode, loops with a routed back-edge, retries with RetryConfig, and dynamic workflows written as plain Python with @node and ctx.run_node.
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

<div class="code-sm">

```python {*|1|3|5-8|10}
def remember_language(language: str, tool_context: ToolContext) -> dict:
    ...
    tool_context.state["user:language"] = language
    ...
LANGUAGE = (
    " The customer's preferred language is: {user:language?}. Always answer "
    "in it; if it's empty, answer in the language the customer writes in."
)
...
    tools=[remember_language],  # v5
```

</div>
<p class="src">v5/helpdesk/tools.py and specialists.py</p>

<div class="code-sm">

```text
=== new session · state at start: {"user:language": "Polish"}
USER: Hi again, any news on the return for A-1042 from last time?
```

</div>

<div class="twoeq">
<p class="pt">The coordinator calls <b>remember_language</b> when the customer asks for a language. The second visit starts with it set</p>
<p class="pt">Every specialist's instruction ends with <b>LANGUAGE</b>: ADK fills <code>{user:language?}</code> before each model call, and <b>?</b> makes it optional</p>
</div>

<!--
Writing user: state is a plain assignment from a tool. The coordinator gets remember_language, and its instruction says to call it before transferring if the customer asks for a language. Reading it needs no code: every specialist's instruction ends with LANGUAGE, and ADK fills {user:language?} from state before every model call. The question mark makes it optional, so the template doesn't fail before the language is known. In the trace, the customer asks for Polish in the first visit; the second visit is a brand new session, and its state already holds user:language.
-->

---
routeAlias: memory
---

# Memory is searched, not read by key

<div class="code-sm">

```python {*|1-6|8|10}
class SaveToMemoryPlugin(BasePlugin):
    ...
    async def after_run_callback(self, *, invocation_context: InvocationContext) -> None:
        memory = invocation_context.memory_service
        if memory is not None:
            await memory.add_session_to_memory(invocation_context.session)
...
    plugins=[ToolAuditPlugin(), SaveToMemoryPlugin()],
...
        tools=[lookup_order, change_order, load_memory],
```

</div>
<p class="src">v5/helpdesk/plugins.py, agent.py and specialists.py</p>

<div class="code-sm">

```text
Event 3 · node=billing · author=billing
  tool call     load_memory({"query": "A-1042"})
Event 4 · node=billing · author=billing
  tool result   2 memories, e.g. '[in Polish] Your return R-A-1042 is open. Print your label a'
```

</div>

<div class="twoeq">
<p class="pt">A plugin saves every conversation to the memory service after each run</p>
<p class="pt"><b>load_memory</b> is built in: billing searches this customer's past sessions</p>
</div>

<!--
State holds known keys; Memory is searched. SaveToMemoryPlugin hands the session to the memory service after every run, so every conversation becomes searchable. billing gets ADK's built-in load_memory tool, and its instruction says to use it when the customer mentions an earlier conversation. In the trace's second visit, the customer asks about the return from last time; billing searches for A-1042, finds the earlier conversation, and answers about return R-A-1042 without touching change_order. InMemoryMemoryService matches keywords, which is enough for an order number. A production memory service, like Vertex AI Memory Bank, extracts facts and searches by meaning, with the same tool and the same plugin.
-->

---
routeAlias: temp
---

# <code>temp:</code> lives for one run, and a pause ends the run

<div class="code-sm">

```python {*|1-3|6-8}
        # v5: temp: state lives for this run only and is never saved, so the
        # count starts from zero on every customer message.
        tool_context.state["temp:tool_calls"] = tool_context.state.get("temp:tool_calls", 0) + 1
        return None

    async def after_run_callback(self, *, invocation_context: InvocationContext) -> None:
        count = invocation_context.session.state.get("temp:tool_calls", 0)
        print(f"[tool_audit] {count} tool call(s) in this run")
```

</div>
<p class="src">v5/helpdesk/plugins.py (ToolAuditPlugin)</p>

<div class="twoeq">
<div class="col">
<p class="pt">The confirmation pause ends a run: the customer's “yes” is a <b>new run</b></p>
<p class="pt">So the pending <b>order_change</b> stays plain session state, not <b>temp:</b></p>
</div>
<div class="col code-sm">

```text
Event 7 · node=confirm · author=change_order
  PAUSED        waiting for the customer to confirm
[tool_audit] 3 tool call(s) in this run
...
[tool_audit] 1 tool call(s) in this run
```

</div>
</div>

<!--
The trap with temp: it is cleared after every run, and a human-in-the-loop pause ends the run. When the customer answers yes, that is a new run, so a temp: key set before the pause would be gone. That's why v4 and v5 keep the pending order_change as plain session state. temp: is for things that only matter within one run; v5 uses it for the audit plugin's tool-call counter. In the trace, the first visit counts 3 calls before the pause and 1 after it, because the counter starts from zero on every customer message.
-->

---
routeAlias: demo
---

# The helpdesk, running

<div class="flow">
<div class="node dk">Customer</div><div class="arr"></div>
<div class="node dk acc">helpdesk<br>(LLM)</div><div class="arr"></div>
<div class="node dk acc">billing<br>(LLM)</div><div class="arr"></div>
<div class="node dk">change_order<br>(code)</div><div class="arr"></div>
<div class="node dk">Customer<br>confirms</div>
</div>
<ol class="lst dkl">
<li>Ask to return A-1042 in adk web and follow the event trace</li>
<li>Pause at the confirmation, then resume with “yes”</li>
<li>Start a new session: the language and the past ticket carry over</li>
</ol>

<!--
Four minutes. Keep a recorded fallback in case of network problems. Point 1: run the final agent (v5) in adk web, ask to return A-1042 and reply in Polish, and click through the events: the transfer to billing, the change_order tool call, the route event and the state_delta. Point 2: the workflow pauses at confirm; show that the session is waiting, then answer yes and watch apply_change and report run. Point 3: start a new session and ask about the return from last time: the state already holds user:language and billing finds the earlier ticket with load_memory. Repo: github.com/adri0/helpdesk-agent, folder v5/.
-->

---
routeAlias: prod
---

# v6: an eval case checks the tool calls and the reply

<div class="code-sm">

```json {*|1|3|5|7-14}
      "eval_id": "no_article_no_loop",
      ...
                "text": "How to check the product catalog?"
      ...
                "text": "I don't have a help article about that. Please contact our support team."
      ...
            "tool_uses": [
              ...
                  "agent_name": "tech"
                },
                "name": "transfer_to_agent"
              ...
                "name": "search_help_articles"
              }
            ]
```

</div>
<p class="src">v6/tests/helpdesk.evalset.json</p>

<div class="twoeq">
<div class="col">
<p class="pt"><b>Five cases</b>: routing, the in-transit policy, help articles, the card guardrail, and the loop found with Gemini</p>
<p class="pt"><b>Thresholds</b>: tool_trajectory_avg_score 1.0, response_match_score 0.5</p>
</div>
<div class="col">
<p class="pt"><b>pytest tests</b> or <b>adk eval</b>; offline with scripted models in about 8 s</p>
<p class="pt">Also: LLM-judged metrics, and simulated users for multi-turn tests</p>
</div>
</div>

<!--
Section 6: going to production. The agents are unchanged from v5; v6 adds what you need to ship them. First, evaluation. An eval case is a customer message plus the expected tool calls, the trajectory, and the expected reply. This one protects against the transfer loop we found with Gemini in section 3: "How to check the product catalog?" must go to tech, search the help articles, and end with the fallback answer, with no transfer back. The five cases protect routing, the shipped-order policy, the card guardrail and that loop. The thresholds are in test_config.json: the tool calls must match exactly (trajectory score 1.0), and the reply needs a ROUGE word overlap of at least 0.5, so a real model's wording can vary. It runs as pytest tests or adk eval, and offline with scripted models in about 8 seconds, so it can run in CI. Cases that pause for the customer's confirmation stay in trace.py, because an eval case can't answer the pause. In one line: ADK also has LLM-judged metrics and user simulation for multi-turn tests.
-->

---
routeAlias: a2a
---

# Serve it over A2A, then deploy with one command

<div class="code-sm">

```python {*|1-5|7}
runner = Runner(
    app=app,
    session_service=InMemorySessionService(),
    memory_service=InMemoryMemoryService(),
)

a2a_app = to_a2a(app.root_agent, port=8001, runner=runner)
```

</div>
<p class="src">v6/helpdesk/a2a_server.py</p>

<div class="twoeq">
<div class="col">
<p class="pt">Serves an agent card at <b>/.well-known/agent-card.json</b></p>
<p class="pt">An order question returns a <b>completed</b> task. A cancellation returns <b>input-required</b> with the confirmation question: v4's pause carries over</p>
</div>
<div class="col code-sm">

```bash
adk deploy cloud_run \
  --project YOUR_PROJECT --region europe-west1 \
  --with_ui --a2a --otel_to_cloud \
  helpdesk
```

<p class="small">Also agent_engine and gke. Real storage: pass session and memory service URIs</p>
</div>
</div>

<!--
A2A: to_a2a turns the agent into an A2A server. Building the Runner from the App keeps the plugins, tool audit and save to memory; to_a2a on the root agent alone would skip them. It serves an agent card listing the helpdesk and its specialists' tools as skills. Verified offline: "Where is my order A-1044?" comes back as a completed task, and "Please cancel order A-1043" comes back in the input-required state with the confirmation question, so the pause from v4 carries over to A2A. Another agent, in ADK with RemoteA2aAgent or in any other framework, can call the helpdesk this way. Deploy: one command. --with_ui also deploys the dev UI, --a2a adds the A2A endpoint, --otel_to_cloud sends OpenTelemetry traces, metrics and logs to Google Cloud. The in-memory services lose everything on restart, so point them at real storage with --session_service_uri and --memory_service_uri. adk deploy agent_engine and gke deploy the same folder to Agent Runtime or GKE. Tracing: locally, adk web's Trace tab; deployed, OpenTelemetry to Cloud Trace. The deploy wasn't run from the repo; it needs a Google Cloud project.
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
routeAlias: versions
---

# The same agent, from v1 to v6

<div class="code-sm">

````md magic-move {lines: false}
```python
# v1/helpdesk/agent.py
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
```python {13-14,19}
# v2/helpdesk/agent.py
root_agent = Agent(
    name="helpdesk",
    model="gemini-3.5-flash-lite",
    description="Answers customer questions about orders and how the shop works.",
    instruction=(
        "You are the helpdesk of an online shop. "
        "For questions about an order, call lookup_order with the order number. "
        "For how-to questions, call search_help_articles and answer from the "
        "articles. Answer in one or two friendly sentences. "
        "If they ask about an order without a number, ask for it."
    ),
    tools=[lookup_order, help_articles],
    before_model_callback=block_card_numbers,
    output_key="last_reply",
)


app = App(name="helpdesk", root_agent=root_agent, plugins=[ToolAuditPlugin()])
```
```python {6-7,12-14,16}
# v3/helpdesk/agent.py
    return Agent(
        name="helpdesk",
        model=MODEL,
        instruction=(
            "You are the helpdesk of an online shop. Don't answer questions "
            "yourself: transfer each one to the specialist that fits it best. "
            # "Don't answer yourself" left helpdesk no way to end a conversation:
            # when a specialist sent a question back, it transferred it again, and
            # helpdesk and tech passed it back and forth. This gives it a way to
            # finish when no specialist can help.
            "If no specialist fits the question, or a specialist has sent it "
            "back to you, don't transfer it again: answer briefly yourself, "
            "saying that the shop's helpdesk can't help with that."
        ),
        sub_agents=[make_billing(), make_tech()],
        before_model_callback=block_card_numbers,
    )
```
```python {7,10}
# v4/helpdesk/specialists.py
def make_billing() -> Agent:
    return Agent(
        name="billing",
        model=MODEL,
        ...
        # v4: a Workflow in tools becomes a tool that runs the whole graph.
        ...
        disallow_transfer_to_parent=True,
        tools=[lookup_order, change_order],
```
```python {5,7,15}
# v5/helpdesk/agent.py
root_agent = Agent(
    name="helpdesk",
    model=MODEL,
    description="Front desk: routes each customer question to the right specialist.",
    ...
    tools=[remember_language],  # v5
    sub_agents=[make_billing(), make_tech()],
    before_model_callback=block_card_numbers,
)

app = App(
    name="helpdesk",
    root_agent=root_agent,
    plugins=[ToolAuditPlugin(), SaveToMemoryPlugin()],
)
```
```python {1-5,7}
# v6/helpdesk/a2a_server.py
runner = Runner(
    app=app,
    session_service=InMemorySessionService(),
    memory_service=InMemoryMemoryService(),
)

a2a_app = to_a2a(app.root_agent, port=8001, runner=runner)
```
````

</div>

<!--
Optional, before the takeaways: how far the agent has come, one click per version, each step copied from the repo. v1: one instruction, one tool. v2: the MCP help articles join lookup_order, the card-number guardrail is a before_model_callback, and the tool-audit plugin is registered on the App. v3: the coordinator transfers to billing and tech, and may answer itself when no specialist fits. v4: billing gets change_order, a Workflow used as a tool. v5: the coordinator gets remember_language, and the App gets SaveToMemoryPlugin. v6: the agents are unchanged, and the App is served over A2A. The deck checks these against the code with python slides/check_code.py.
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
<p class="small dkl">ReAct paper: arxiv.org/abs/2210.03629</p>
<p class="small dkl">Sample agent: github.com/adri0/helpdesk-agent</p>
</div>

<!--
Sources used for this deck (checked Dec 8, 2026): adk.dev/2.0 and adk.dev/graphs (routes, human input, dynamic workflows); developers.googleblog.com/en/why-we-built-adk-20; arxiv.org/abs/2210.03629 (ReAct); pypi.org/project/google-adk.
-->
