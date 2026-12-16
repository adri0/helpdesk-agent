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

Helpdesk agent, built step by step with ADK

<div class="cover-by">Adriano Oliveira · ING · 16 Dec 2026</div>

<!--
Welcome. This talk is for people who build with LLMs, from those who have shipped agents to those who have only called a chat API. Goal: by the end you should understand how ADK thinks (events, state, agents and workflows), and know where it fits among agent frameworks. Everything here reflects ADK 2.x (2.16 in Python as of early December 2026). Many tutorials online still show 1.x APIs.
-->

---
routeAlias: hook
---

# What is an agent?

<p class="lede">Software that can decide and take action. Not necessarily an AI model, and not necessarily a chatbot.</p>

<table class="tbl hooktbl">
<thead>
<tr><th style="width:46%">Characteristics</th><th style="width:54%">AI lingo</th></tr>
</thead>
<tbody v-click>
<tr><td>Reasoning</td><td><b>LLM</b>, foundation model</td></tr>
<tr><td>Take action</td><td><b>Tools</b></td></tr>
<tr><td>Remember things from past interactions</td><td><b>State</b> and memory</td></tr>
<tr><td>Behave reliably</td><td><b>Determinism</b> where it matters and predictable</td></tr>
<tr><td>Inspectable</td><td><b>Observability, logs & metrics</b></td></tr>
<tr><td>Measurable quality</td><td><b>Evaluation</b></td></tr>
<tr><td>Run for real users</td><td><b>Deployment</b></td></tr>
</tbody>
</table>

<!--
Start with a definition that isn't tied to today's hype. An agent is software that can decide and take action. Deciding means choosing the next step from what it observes rather than running a fixed script; acting means changing something outside itself. That idea is older than LLMs: a thermostat or a trading bot is an agent in this sense, and neither is a chatbot. In this talk, the deciding is done by an LLM. Before revealing the table, ask the room: what characteristics should an agent have? Collect a few answers.

[click] Then go down the list of what a useful agent must be able to do, and what each one needs. Reasoning, deciding what to do next, needs a foundation model. Taking action needs tools. Remembering past interactions needs state and memory. Reliability needs determinism where it matters: actions that are predictable and observable, so you can see which step went wrong. It has to be evaluated before it ships, and deployed so it can run for real users. Provocation for the room: you can write an agent in 30 lines of Python, a loop, a model call and a dict of tools. That's a demo. Everything on this list is what a framework is really for, and each row comes back as a section of this talk.
-->

---
routeAlias: loop
---

# The foundation of LLM-based agents: reasoning and acting

<div class="flow">
<div class="node">User goal</div><div class="arr"></div>
<div class="node llm">Reason:<br>what next?</div><div class="arr"></div>
<div class="node">Act:<br>call a tool</div><div class="arr"></div>
<div class="node">Observe<br>the result</div>
</div>
<p class="loopnote">↺ Repeat until the model decides it can answer</p>



<div class="col" style="margin-top:1rem; margin-bottom:2rem">
<p class="pt"><b>One-shot LLM calls</b> are an inefficient way to reach a goal: the model can’t check anything or correct itself</p>
<p class="pt"><b>In Claude or ChatGPT</b> this loop is already built in. In your own application, you build it, or a framework does</p>
</div>


<p class="small" style="margin-top:0.8rem !important">Yao et al., “ReAct: Synergizing Reasoning and Acting in Language Models”, ICLR 2023 (arXiv 2210.03629)</p>

<!--
This is the ReAct pattern, from the paper "ReAct: Synergizing Reasoning and Acting in Language Models" by Yao and colleagues. The model reasons about what to do next, acts by calling a tool, observes the result, and repeats until it can answer. The point of the paper: interleaving reasoning with actions works much better than either alone. A single one-shot call to an LLM is not an efficient way to reach a goal: the model has to get everything right in one go, with no way to look anything up or correct itself. When you use Claude or ChatGPT, this reasoning-and-acting loop is already built in, so it's easy to forget it's there. In your own application, you have to build it, or use a framework that does. For the less experienced: a "tool" is just a function the model is allowed to call, described by a name, a description and a JSON schema for its arguments. Key point: in this loop, the model is in control of the flow. That is powerful, and also the source of most production problems.
-->

---
routeAlias: determinism
clicks: 5
---

# Prioritising determinism

<p class="lede">A production-grade agent needs all four of these. An LLM can't guarantee any of them; deterministic code can.</p>

<div class="cards4 big4" style="margin-top:1.6rem">
<div class="card step" :class="{ on: $clicks === 1, off: $clicks > 0 && $clicks < 5 && $clicks !== 1 }"><h3>Predictability</h3><p class="cbody">The same input gives the same result, every time</p></div>
<div class="card step" :class="{ on: $clicks === 2, off: $clicks > 0 && $clicks < 5 && $clicks !== 2 }"><h3>Observability</h3><p class="cbody">Every step can be traced, logged and explained</p></div>
<div class="card step" :class="{ on: $clicks === 3, off: $clicks > 0 && $clicks < 5 && $clicks !== 3 }"><h3>Security</h3><p class="cbody">Rules can't be talked around by a prompt</p></div>
<div class="card step" :class="{ on: $clicks === 4, off: $clicks > 0 && $clicks < 5 && $clicks !== 4 }"><h3>Latency and cost</h3><p class="cbody">No model call, no tokens, no waiting</p></div>
</div>

<p class="lede prodline">Rule-based agents did too little; LLM agents can do too much. Determinism finds the balance: the agent does just what it needs to.</p>
<p class="lede tight">So if a step can be deterministic, it should be. Use an LLM only where judgment is needed.</p>

<!--
The design principle behind the rest of the talk. A demo agent can get away with surprises; a production-grade agent can't. In production you need four things, and an LLM can't guarantee any of them, while standard code can: predictability, because the same input gives the same result; observability, because every step can be traced and explained; security, because a rule in code can't be talked around by a clever prompt; and lower latency and cost, because there's no model call. Think of where agents came from: the old rule-based agents did too little, they could only follow the paths someone wrote down. LLM agents swing the other way and can do too much: call a tool nobody expected, improvise a policy. Determinism is how you find the balance, so the agent does just what it needs to do, and no more. So prioritising determinism isn't a style preference, it's what makes the agent production-grade: if a step can be deterministic, it should be. Use an LLM only for the steps that really need judgment, like understanding a free-text message, and put everything else in code. Checking whether an order can still be cancelled doesn't need a model. Real systems mix both, step by step, and ADK 2.0 covers the whole range natively. We'll see exactly this in v4: the LLMs route, and a workflow in code applies the cancellation policy.
-->

---
routeAlias: what
---

# ADK: Agent Development Kit

<div class="twoeq adkwhat">
<div class="adkid">
<img src="/adk-logo.png" alt="ADK logo">
<div class="gbar"><span></span><span></span><span></span><span></span></div>
</div>
<div class="col adkpts">
<p class="pt"><b>Similar job as LangChain and LangGraph</b>, more opinionated, higher level</p>
<p class="pt"><b>Runs the loop</b> for you</p>
<p class="pt"><b>Built in</b>: tools, memory, evaluation, deployment</p>
<p class="pt"><b>Open source</b>, by Google</p>
<p class="pt"><b>LLM agents and code workflows</b>, mixed</p>
<p class="pt"><b>Code-first</b>, model-agnostic, MCP and A2A</p>
<p class="pt"><b>Python</b>, Java, Kotlin, Go, TypeScript</p>
</div>
</div>

<!--
ADK, the Agent Development Kit, is Google's open-source, code-first framework for orchestrating LLM agents, and it packages the three ideas we just saw. First, the loop: ADK runs the reason, act, observe cycle for you. You write an instruction and give the agent its tools, and the framework handles the model calls, the tool calls and feeding the results back. Second, the list from the first slide: tools, state and memory, observability, evaluation and deployment all come built in, with a dev UI and CLI in the box. Third, determinism: LLM agents let the model pick the next step; graph workflows, new in ADK 2.0, let your code decide; and agents, tools and workflows nest inside each other, so you can mix both. Code-first is the most important design choice: agents are software, so you get unit tests, code review, CI and version control. Model-agnostic: tuned for Gemini, but you can plug in Claude, GPT or open models through LiteLLM; some built-in tools, like Google Search grounding, only work with Gemini. Open protocols: MCP lets you reuse any MCP server as a toolset, and A2A lets an ADK agent call or be called by agents built in other frameworks. The same concepts exist in Python, Java, Kotlin, Go and TypeScript. Functionally it does the same job as LangChain and LangGraph; ADK is more opinionated and higher level, where LangGraph gives you lower-level building blocks. Choose by ecosystem and how much control you need.
-->

---
routeAlias: roadmap
---

# What we’ll build: a helpdesk for an online shop

<p class="lede">A customer writes in. Our agent works out what they need, then answers, or cancels the order or starts a return once the customer confirms.</p>

<div class="road">
<div class="rrow"><p class="rnum">01</p><p class="rtxt">Anatomy of an ADK agent</p><p class="rver"><b>v1</b> answers a question about an order</p></div>
<div class="rrow"><p class="rnum">02</p><p class="rtxt">Giving the agent capabilities: tools, MCP, callbacks</p><p class="rver"><b>v2</b> also answers how-to questions, safely</p></div>
<div class="rrow"><p class="rnum">03</p><p class="rtxt">Composing agents: with an LLM, and with code</p><p class="rver"><b>v3</b> hands off to billing and tech<br><b>v4</b> cancels orders and starts returns</p></div>
<div class="rrow"><p class="rnum">04</p><p class="rtxt">State and memory</p><p class="rver"><b>v5</b> recognises returning customers</p></div>
<div class="rrow"><p class="rnum">05</p><p class="rtxt">Demo: the agent running</p><p class="rver"></p></div>
<div class="rrow"><p class="rnum">06</p><p class="rtxt">Going to production</p><p class="rver"><b>v6</b> tested, served over A2A, deployed</p></div>
<div class="rrow"><p class="rnum">07</p><p class="rtxt">Takeaways and Q&amp;A</p><p class="rver"></p></div>
</div>

<p class="small" style="margin-top:0.6rem !important">Code: github.com/adri0/helpdesk-agent, one folder per version</p>

<!--
Here's what we'll build over the next 35 minutes: one helpdesk agent for an online shop, in six versions, across seven parts. Each section changes the same agent and explains which concept the change shows. Part 1, the anatomy of an agent: v1 answers one question about an order, and shows the Agent, the Runner, Events and State. Part 2, capabilities: v2 adds help articles over MCP, a guardrail callback and a plugin. Part 3, composing agents, is the core of the talk: v3 splits the agent into a coordinator with billing and tech specialists, composed by an LLM; v4 lets billing cancel orders and start returns through a workflow in code, with the customer confirming. Part 4: v5 remembers returning customers, with state prefixes and Memory. Then a demo, and part 6, production: v6 adds an eval set, an A2A server and the deploy command. Three takeaways to finish. Every version runs offline with python trace.py --offline, so you can follow along after the talk. Questions are welcome at any point, but I’ll keep a short Q&A at the end as well.
-->

---
routeAlias: v1
---

# v1, the first capability: answering questions about orders

<div class="twoeq evointro">
<img class="evo" src="/evolution-v1.svg" alt="v1: one agent with an order tool">
<div class="col">
<p class="pt"><b>One agent</b>: the shop's helpdesk</p>
<p class="pt"><b>One tool</b>: looks up an order by its number</p>
<p class="pt">“Where is my order A-1042?” gets the order's status and delivery date</p>
</div>
</div>

<!--
This is where the agent starts, v1 in the evolution sketch: one agent, the helpdesk, with one tool that looks up an order. It can answer one kind of question, like "Where is my order A-1042?", with the order's status and delivery date. Each later version adds to this picture, with its new parts in orange. Next, the code for this agent.
-->

---
routeAlias: agent
---

# An agent is an instruction, a model, tools and an output

<div class="two widecode">
<div class="col">
<p class="pt step" :class="{ on: $clicks === 1, off: $clicks > 0 && $clicks !== 1 }"><b>instruction</b>: the system prompt, can read state like {last_reply}</p>
<p class="pt step" :class="{ on: $clicks === 2, off: $clicks > 0 && $clicks !== 2 }"><b>model</b>: a Gemini id, or another provider via LiteLLM</p>
<p class="pt step" :class="{ on: $clicks === 3, off: $clicks > 0 && $clicks !== 3 }"><b>tools</b>: functions the model may call</p>
<p class="pt step" :class="{ on: $clicks === 4, off: $clicks > 0 && $clicks !== 4 }"><b>output_key</b>: save the answer into session state</p>
<!-- <p class="small">Try it: adk web opens a local dev UI</p> -->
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

```trace {*|3-4|6-7|9-10|12-14}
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
routeAlias: tools
---

# Any Python function can be a tool: the docstring becomes the schema

<div class="two">
<div class="col">
<p class="pt step" :class="{ on: [1, 2].includes($clicks), off: $clicks > 0 && ![1, 2].includes($clicks) }"><b>Functions</b>: type hints and docstring, written for the model</p>
<p class="pt step" :class="{ on: [3].includes($clicks), off: $clicks > 0 && ![3].includes($clicks) }"><b>Built-in</b>: search, code execution (some Gemini-only)</p>
<p class="pt step" :class="{ on: [4].includes($clicks), off: $clicks > 0 && ![4].includes($clicks) }"><b>OpenAPI</b>: tools generated from a spec</p>
<p class="pt step" :class="{ on: [5].includes($clicks), off: $clicks > 0 && ![5].includes($clicks) }"><b>McpToolset</b>: any MCP server</p>
<p class="pt step" :class="{ on: [6].includes($clicks), off: $clicks > 0 && ![6].includes($clicks) }"><b>AgentTool</b>: another agent, called like a function</p>
</div>

<div class="col code-sm">

```python {*|1|2-10|17-18|19|20|21}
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

# Other tool sources go in the same tools=[...] list
from google.adk.tools import google_search
tools=[google_search]
tools=[OpenAPIToolset(spec_str=spec, spec_str_type="yaml")]
tools=[McpToolset(connection_params=StdioConnectionParams(...))]
tools=[AgentTool(billing)]
```

<p class="src">lookup_order: v1/helpdesk/tools.py</p>
</div>

</div>

<!--
Section 2: giving the agent capabilities. Recap from v1: ADK reads the function name, the type hints and the docstring, and builds the JSON schema the model sees. So the docstring is a prompt: write it for the model. The other tool sources share one interface, so the agent doesn't care where a tool comes from: built-in tools like search and code execution, some of them Gemini-only; tools generated from an OpenAPI spec; any MCP server through McpToolset, which is next; and AgentTool, which wraps a whole agent so another agent can call it like a function. AgentTool comes back in section 3. Click through the one-liners: each source plugs into the same tools list, so swapping one for another doesn't change the agent. The OpenAPI line expects the spec as a string; the MCP line is shortened, the full version with its stdio server is on the MCP slide.
-->

---
routeAlias: v2
---

# v2, a new capability: answering how-to questions

<div class="twoeq evointro">
<div class="beforeafter">
<img class="evo" src="/evolution-v1.svg" alt="Before, v1: one agent with an order tool">
<div class="arr"></div>
<img class="evo" src="/evolution-v2.svg" alt="After, v2: the agent gets MCP tools and a guardrail, new parts in orange">
</div>
<div class="col">
<!-- <p class="evonew">New in v2, in orange</p> -->
<p class="pt"><b>MCP tools</b>: the shop's help articles, so the agent can answer how-to questions</p>
<p class="pt"><b>Guardrail</b>: a callback that keeps card numbers away from the model</p>
</div>
</div>

<!--
v2 gives the agent a new capability: besides questions about an order, it can now answer how-to questions from the shop's help articles. Before and after: on the left, v1 as we left it, one agent with the order tool; on the right, v2, with the new parts in orange. The MCP tools: a small MCP server with the help articles, next to the order tool from v1. And the guardrail: a callback that stops card numbers before they reach the model. We take them in that order: MCP on the next two slides, then callbacks.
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

```trace {*|6-8|10-11|13-14}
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
<p class="pt"><b>A common way to build guardrails</b>: check inputs and outputs, block what breaks a rule</p>
<p class="pt">v2’s guardrail: “Please charge my card 4111 …” gets one reply Event and <b>no model call</b></p>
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
Six hooks: before and after agent, model and tool. The contract is simple: return None and execution continues; return an object and ADK uses it instead of making the call. This is the most common way to implement guardrails in ADK: a before_model_callback checks the input before the model sees it, an after_model_callback checks the reply before the customer does, and a before_tool_callback can block a risky tool call or its arguments. Because it's code, it can't be talked around by a prompt. v2's guardrail, block_card_numbers, is a before_model_callback. It checks the customer's message with a regex and a Luhn check; if there's no card number it returns None and the model call goes ahead. If there is, it returns its own LlmResponse, so the model is never called and the card number never reaches it. In the trace for "Please charge my card 4111 …" there is one reply Event and no tool call. Plugins have the same hooks but are registered once on the App, for every agent: v2's ToolAuditPlugin prints a [tool_audit] line for every tool call, which is the line we saw in the last trace. 4111 1111 1111 1111 is a standard test card number.
-->

---
routeAlias: v3
---

# v3, a new shape: specialists for orders and for how-to questions

<div class="twoeq evointro top">
<div class="beforeafter">
<img class="evo" src="/evolution-v2.svg" alt="Before, v2: one agent with an order tool, MCP tools and a guardrail">
<div class="arr"></div>
<img class="evo" src="/evolution-v3.svg" alt="After, v3: a coordinator with billing and tech specialists, new parts in orange">
</div>
<div class="col">
<p class="pt"><b>Coordinator</b>: the helpdesk now only decides who should answer</p>
<p class="pt"><b>billing</b> takes the order questions, <b>tech</b> the how-to questions</p>
<h3 class="why">Why split?</h3>
<p class="pt"><b>More predictable</b>: a short prompt and few tools leave the model fewer ways to go wrong</p>
<p class="pt"><b>Safer</b>: each agent gets only the tools it needs</p>
<p class="pt"><b>Easier to test</b>: each specialist can be evaluated and traced on its own</p>
</div>
</div>

<!--
Section 3: composing agents, the core of the talk. v3 doesn't add a new capability; it changes the agent's shape. Before and after: on the left, v2 as we left it, one agent doing everything; on the right, v3, with the new parts in orange. The helpdesk becomes a coordinator that only decides who should answer, and two specialists do the work: billing, with the order tool, and tech, with the help articles. Why split at all? It's the determinism principle again, applied to the model itself. One agent with every tool and every instruction has more choices at every step, so it gets less predictable, and harder to prompt and test, as it grows. A small, task-focused agent has a short prompt and only a few tools: fewer ways to go wrong, so it behaves more consistently. It's also safer, because each agent only gets the tools it needs, so tech can't touch orders. And each specialist can be evaluated and traced on its own. Next, the code.
-->

---
routeAlias: collab
---

# A coordinator hands questions to specialists

<div class="two widecode">
<div class="col">
<p class="pt step" :class="{ on: [4].includes($clicks), off: $clicks > 0 && ![4].includes($clicks) }"><b>helpdesk</b> becomes a coordinator with no tools of its own</p>
<p class="pt step" :class="{ on: [1, 3].includes($clicks), off: $clicks > 0 && ![1, 3].includes($clicks) }"><b>billing</b> gets lookup_order, <b>tech</b> gets the help articles</p>
<p class="pt step" :class="{ on: [2].includes($clicks), off: $clicks > 0 && ![2].includes($clicks) }">The <b>description</b> lines are routing prompts</p>
<p class="pt step" :class="{ on: [4].includes($clicks), off: $clicks > 0 && ![4].includes($clicks) }"><b>sub_agents</b>: the specialist takes over. <b>AgentTool</b>: it is called like a function</p>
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
In v3, helpdesk becomes a coordinator with no tools of its own. billing gets lookup_order, and tech gets the help articles over MCP. Each specialist is built by a function, because an agent can have only one parent. The coordinator's model picks a specialist by reading each one's description, so descriptions are routing prompts: a vague one sends messages to the wrong place. sub_agents=[make_billing(), make_tech()] wires them in: the coordinator's model transfers control and the specialist takes over the conversation. The alternative is tools=[AgentTool(...)]: the coordinator calls the specialist like a function and gets the answer back. We'll compare the two in a moment.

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

<div class="code-sm code-tall">

```trace {*|3-4|6-12|14-22}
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

```trace {*|6-8|9|11-15}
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

# v4, a new capability: cancels and returns, where code decides the steps

<div class="twoeq evointro top">
<div class="beforeafter">
<img class="evo" src="/evolution-v3.svg" alt="Before, v3: a coordinator with billing and tech specialists">
<div class="arr"></div>
<img class="evo tall" src="/evolution-v4.svg" alt="After, v4: billing gets a workflow tool, new part in orange">
</div>
<div class="col">
<p class="pt"><b>change_order</b>: billing's new tool is a Workflow. Code applies the policy, the customer confirms, then the order is cancelled or a return starts</p>
<p class="pt"><b>The v3 team stays</b>: the coordinator routes, billing picks a tool and writes the reply</p>
<h3 class="why">Why a workflow?</h3>
<p class="pt"><b>Real changes</b>: cancels and returns change orders and move money, so the steps always run in the same order</p>
<p class="pt"><b>Policy in code</b>: what's allowed can't be talked around by a prompt</p>
<p class="pt"><b>Refunds follow</b>: from a cancel (now) or a return (once the item is back), never asked for directly</p>
</div>
</div>

<!--
Section 3, part 2. Before and after: on the left, v3 as we left it, the coordinator with billing and tech; on the right, v4, with the new part in orange. The team is exactly as it was, and billing gets one new tool, change_order, which is a Workflow. Why? Cancelling an order or starting a return changes real orders and moves money, so those steps must always run in the same order and follow the shop's rules. The LLMs still decide what the customer wants: coordinator, then billing, then which tool. Inside the workflow, code decides what's allowed and the customer confirms. Customers never ask for a refund directly: it follows from a cancellation, immediately, or from a return, once the item reaches the warehouse.
-->

---
routeAlias: v4-graph
---

# A workflow as a tool: four lines of edges

<div class="wf">
<svg viewBox="0 0 1100 174" role="img" aria-label="billing calls the change_order workflow. Inside: START, check_order, then POSSIBLE goes to confirm, apply_change and report, while NOT_POSSIBLE goes straight to report. report's output goes back to billing, which writes the reply.">
<defs><marker id="wfa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" class="wf-head"/></marker></defs>
<rect class="wf-frame" x="140" y="6" width="740" height="162" rx="12"/>
<text class="wf-title" x="160" y="32">change_order(order_id, action)</text>
<text class="wf-sub" x="458" y="32">a Workflow, used as billing's tool</text>
<rect class="wf-llm" x="0" y="62" width="100" height="40" rx="8"/><text class="wf-t" x="50" y="87">billing</text>
<line class="wf-e" x1="100" y1="82" x2="166" y2="82" marker-end="url(#wfa)"/>
<circle class="wf-start" cx="175" cy="82" r="7"/><text class="wf-l" x="175" y="112">START</text>
<line class="wf-e" x1="182" y1="82" x2="213" y2="82" marker-end="url(#wfa)"/>
<rect class="wf-code" x="215" y="62" width="130" height="40" rx="8"/><text class="wf-t" x="280" y="87">check_order</text>
<line class="wf-e wf-yes" x1="345" y1="82" x2="438" y2="82" marker-end="url(#wfa)"/><text class="wf-l wf-yes-l" x="391" y="73">POSSIBLE</text>
<rect class="wf-human" x="440" y="62" width="100" height="40" rx="8"/><text class="wf-t" x="490" y="87">confirm</text>
<line class="wf-e" x1="540" y1="82" x2="578" y2="82" marker-end="url(#wfa)"/>
<rect class="wf-code" x="580" y="62" width="135" height="40" rx="8"/><text class="wf-t" x="647" y="87">apply_change</text>
<line class="wf-e" x1="715" y1="82" x2="753" y2="82" marker-end="url(#wfa)"/>
<rect class="wf-code" x="755" y="62" width="90" height="40" rx="8"/><text class="wf-t" x="800" y="87">report</text>
<path class="wf-e wf-no" d="M280 102 V140 Q280 152 292 152 H788 Q800 152 800 140 V104" marker-end="url(#wfa)"/><text class="wf-l" x="540" y="145">NOT_POSSIBLE: the customer is never asked</text>
<line class="wf-e" x1="845" y1="82" x2="913" y2="82" marker-end="url(#wfa)"/>
<rect class="wf-llm" x="915" y="56" width="183" height="52" rx="8"/><text class="wf-t" x="1006" y="78">billing</text><text class="wf-t" x="1006" y="97">writes the reply</text>
</svg>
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

```python {*|3|5-6|1,8-18|20-21}
RETURN_WINDOW_DAYS = 14
...
def check_order(ctx: Context, node_input: OrderChange):
    ...
    if order["status"] == "processing":
        change = {"action": "cancel", "order_id": order_id, "amount_eur": order["total_eur"]}
    ...
    elif order["status"] == "delivered":
        days = (date.today() - date.fromisoformat(order["delivered_on"])).days
        if days > RETURN_WINDOW_DAYS:
            return _not_possible(
                f"Order {order_id} was delivered {days} days ago, so the "
                f"{RETURN_WINDOW_DAYS}-day return window has closed."
            )
        change = {
            "action": "return",
            ...
        }
    ...
    ctx.state["order_change"] = change  # shared with the nodes after the confirmation
    return Event(route="POSSIBLE", output=change)
```

</div>
<p class="src">v4/helpdesk/tools.py and change_order.py</p>

<div class="cards3">
<div class="card"><h3>A type hint converts the input</h3><p class="cbody">The tool's arguments arrive as <code>node_input: OrderChange</code></p></div>
<div class="card"><h3>ctx.state for later</h3><p class="cbody">What will happen and the amount, for the nodes after the confirmation</p></div>
<div class="card"><h3>An Event picks the edge</h3><p class="cbody"><code>route</code> picks the next node, <code>output</code> becomes its input</p></div>
</div>

<!--
The code steps live in change_order.py as ordinary functions. check_order receives the tool's arguments; because of the type hint they arrive as an OrderChange. The body is the shop's policy in code: a processing order can be cancelled with an immediate refund; an order in transit can't be changed yet; a delivered order can be returned within 14 days, RETURN_WINDOW_DAYS, counted from the delivery date; after that check_order takes the NOT_POSSIBLE route with the reason. The action and the amount are decided here, not by the LLM, and saved in ctx.state for the nodes after the customer's confirmation. It returns an Event whose route picks the edge and whose output becomes the next node's node_input. Sample orders: A-1043 is processing, A-1044 is in transit, A-1042 was delivered 6 days ago.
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

<div class="code-sm code-tall">

```trace {*|1-2|4-6|8-9|11-13|15-19|21-25}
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
routeAlias: v5-why
---

# v5, a new capability: remembering the customer

<div class="twoeq evointro top">
<div class="beforeafter">
<img class="evo tall" src="/evolution-v4.svg" alt="Before, v4: a coordinator with billing and tech, billing has a workflow tool">
<div class="arr"></div>
<img class="evo tall" src="/evolution-v5.svg" alt="After, v5: user:language on the coordinator and memory on billing, new parts in orange">
</div>
<div class="col">
<p class="pt"><b>user:language</b>: the next session starts with the customer's language</p>
<p class="pt"><b>memory</b>: billing searches past tickets with load_memory</p>
<h3 class="why">State or Memory?</h3>
<p class="pt"><b>State</b>: read by key; the prefix decides who shares it</p>
<p class="pt"><b>Memory</b>: past conversations, searched across sessions</p>
</div>
</div>

<!--
Section 4. Before and after: on the left, v4 as we left it; on the right, v5, with the new parts in orange. v4 forgets the customer as soon as the conversation ends: come back tomorrow and you start from zero. v5 adds two things. The coordinator remembers the customer's language in user: state, so the next session already knows it. And every conversation is saved to Memory, which billing can search with load_memory, so "the return from last time" means something. The team, the change_order workflow and the policy are exactly as in v4. The two concepts: State is a dictionary on the session that you read by key, and its prefix decides who shares it. Memory is not read by key: you search it, across all of a customer's past sessions. Next slide: the four places to keep things.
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
State is a dictionary on the session, and the key's prefix decides who shares it: no prefix is this session, user: is this customer in every session, app: is everyone, temp: is this run only and is never saved. Memory is different: you don't read a known key, you search it. Artifacts get one sentence: uploaded files, like a photo of a receipt, become versioned Artifacts with SaveFilesAsArtifactsPlugin and an agent reads them with load_artifacts. Each of these is a service: in-memory for dev, a database, or Google Cloud. Swapping one changes the Runner's arguments, not the agents. Caveat: ADK 2.x session storage isn't compatible with 1.x.
-->

---
routeAlias: user-state
---

# <code>user:</code> state follows the customer into the next session

<div class="code-sm">

```python {*|1|3|5-10|12}
def remember_language(language: str, tool_context: ToolContext) -> dict:
    ...
    tool_context.state["user:language"] = language
    ...
LANGUAGE = (
    " The customer's chosen language for every reply: {user:language?}. If a "
    "language is given there, always reply in it, even when the customer "
    "writes in another language. If it's empty, reply in the language the "
    "customer writes in."
)
...
    tools=[remember_language],  # v5
```

</div>
<p class="src">v5/helpdesk/tools.py and specialists.py</p>

<div class="code-sm">

```trace
=== new session · state at start: {"user:language": "Polish"}
USER: Hi again, any news on the return for A-1042 from last time?
...
Event 5 · node=billing · author=billing
  text          Tak, znalazłem: w naszej ostatniej rozmowie otworzyłeś zwrot R-A-1042. Zwrócimy...
```

</div>
<p class="src">v5/trace.py --offline: fake models can't translate, so they tag the reply [in Polish]</p>

<div class="twoeq">
<p class="pt">The coordinator calls <b>remember_language</b> to save it</p>
<p class="pt">Every agent's instruction reads it with <code>{user:language?}</code></p>
</div>

<!--
Writing user: state is a plain assignment from a tool. The coordinator gets remember_language, and its instruction says to call it before transferring if the customer asks for a language. Reading it needs no code: every agent's instruction ends with LANGUAGE, and ADK fills {user:language?} from state before every model call. The question mark makes it optional, so the template doesn't fail before the language is known. Two lessons from testing with Gemini: the coordinator needs LANGUAGE too, because it answers greetings itself, and the wording must say the chosen language wins even when the customer writes in another one, or the model follows the message's language. In the trace, the customer asks for Polish in the first visit; the second visit is a brand new session, and its state already holds user:language. The customer writes in English, and the reply is still in Polish. The offline fake models can't translate, so they tag the reply [in Polish]; with Gemini it's real Polish.
-->

---
routeAlias: memory
---

# Memory is searched, not read by key

<div class="code-sm">

```python {*|1-6|8|10,12}
class SaveToMemoryPlugin(BasePlugin):
    ...
    async def after_run_callback(self, *, invocation_context: InvocationContext) -> None:
        memory = invocation_context.memory_service
        if memory is not None:
            await memory.add_session_to_memory(invocation_context.session)
...
    plugins=[ToolAuditPlugin(), SaveToMemoryPlugin()],
...
from google.adk.tools import load_memory
...
        tools=[lookup_order, change_order, load_memory],
```

</div>
<p class="src">v5/helpdesk/plugins.py, agent.py and specialists.py</p>

<div class="code-sm">

```trace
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

```trace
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
routeAlias: v6-why
---

# v6, ready to ship: evals, A2A and deployment

<div class="twoeq evointro top">
<div class="beforeafter">
<img class="evo tall" src="/evolution-v5.svg" alt="Before, v5: the coordinator with billing and tech, user:language and memory">
<div class="arr"></div>
<img class="evo tall" src="/evolution-v6.svg" alt="After, v6: the same helpdesk with evals, A2A and Cloud Run with traces, new parts in orange">
</div>
<div class="col">
<p class="pt"><b>Evals</b>: five cases fail the build when routing or the policy breaks</p>
<p class="pt"><b>A2A</b>: agents in other frameworks call the helpdesk as a remote agent</p>
<p class="pt"><b>Deploy</b>: one command to Cloud Run, with traces in Google Cloud</p>

</div>
</div>

<!--
Section 6. Before and after: on the left, v5 as we just saw it running; on the right, v6, with the new parts in orange. The agents are the same as in v5: v6 adds what you need before other people rely on it. Evals: five cases, each a customer message with the expected tool calls and reply, so a prompt change that breaks routing or the policy fails the build. A2A: the helpdesk becomes a remote agent that agents in other frameworks can call. Deployment: one adk deploy command to Cloud Run, with OpenTelemetry traces sent to Google Cloud. A model change or a prompt tweak can quietly change which specialist gets a question; the eval set is how you find out before customers do.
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
<div class="col code-sm">

```text
Eval Id: no_article_no_loop
Overall Eval Status: PASSED
...
  tool_trajectory_avg_score:  PASSED (1.0)
  response_match_score:       PASSED (1.0)
```

<p class="src">adk eval helpdesk tests/helpdesk.evalset.json, offline</p>
</div>
<div class="col">
<p class="pt"><b>Five cases, all passing</b>: routing, the in-transit policy, help articles, the card guardrail, and the loop found with Gemini</p>
<p class="pt"><b>Thresholds</b>: tool calls must match exactly (1.0), the reply needs 0.5 word overlap</p>
</div>
</div>

<!--
First, evaluation. An eval case is a customer message plus the expected tool calls, the trajectory, and the expected reply. This one protects against the transfer loop we found with Gemini in section 3: "How to check the product catalog?" must go to tech, search the help articles, and end with the fallback answer, with no transfer back. The five cases protect routing, the shipped-order policy, the card guardrail and that loop. The thresholds are in test_config.json: the tool calls must match exactly (trajectory score 1.0), and the reply needs a ROUGE word overlap of at least 0.5, so a real model's wording can vary. Below, adk eval's output for this case, run offline with the scripted models: it passes both thresholds, and the run summary says Tests passed: 5, Tests failed: 0. With --print_detailed_results it also prints the prompt, the expected and actual tool calls, and both replies, side by side. It runs as pytest tests or adk eval, and offline in about 8 seconds, so it can run in CI. Cases that pause for the customer's confirmation stay in trace.py, because an eval case can't answer the pause. In one line: ADK also has LLM-judged metrics and user simulation for multi-turn tests.
-->

---
routeAlias: a2a
---

# Serve it over A2A, then deploy with one command

<div class="twoeq">
<div class="col code-sm">

```python {*|1-5|7}
runner = Runner(
    app=app,
    session_service=InMemorySessionService(),
    memory_service=InMemoryMemoryService(),
)

a2a_app = to_a2a(app.root_agent, port=8001, runner=runner)
```

<p class="src">v6/helpdesk/a2a_server.py</p>

```bash
adk deploy cloud_run \
  --project YOUR_PROJECT --region europe-west1 \
  --with_ui --a2a --otel_to_cloud \
  helpdesk
```

<p class="small">Also agent_engine and gke. Real storage: pass session and memory service URIs</p>
</div>
<div class="col code-sm">

```jsonc
{
  "name": "helpdesk",
  ...
      "url": "http://localhost:8001",
      "protocolBinding": "JSONRPC",
  ...
  "skills": [
    ...
      "id": "billing_billing-change_order",
      "name": "billing: change_order",
      ...
      "tags": [
        "sub_agent:billing",
        "llm",
        "tools"
      ]
```

<p class="src">GET /.well-known/agent-card.json</p>
</div>
</div>

<div class="twoeq">
<p class="pt">The <b>agent card</b> lists every agent and tool as a skill</p>
<p class="pt">A cancellation comes back <b>input-required</b>: v4's pause carries over</p>
</div>

<!--
A2A: to_a2a turns the agent into an A2A server. Building the Runner from the App keeps the plugins, tool audit and save to memory; to_a2a on the root agent alone would skip them. It serves an agent card listing the helpdesk and its specialists' tools as skills. Verified offline: "Where is my order A-1044?" comes back as a completed task, and "Please cancel order A-1043" comes back in the input-required state with the confirmation question, so the pause from v4 carries over to A2A. Another agent, in ADK with RemoteA2aAgent or in any other framework, can call the helpdesk this way. Deploy: one command. --with_ui also deploys the dev UI, --a2a adds the A2A endpoint, --otel_to_cloud sends OpenTelemetry traces, metrics and logs to Google Cloud. The in-memory services lose everything on restart, so point them at real storage with --session_service_uri and --memory_service_uri. adk deploy agent_engine and gke deploy the same folder to Agent Runtime or GKE. Tracing: locally, adk web's Trace tab; deployed, OpenTelemetry to Cloud Trace. The deploy wasn't run from the repo; it needs a Google Cloud project.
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

# Takeaways

<div class="tk">
<div class="tkrow"><p class="tknum">1</p><p class="tktxt">Events and state are the mental model. Everything else is built on them.</p></div>
<div class="tkrow"><p class="tknum">2</p><p class="tktxt">Find your balance between agentic and deterministic.</p></div>
<div class="tkrow"><p class="tknum">3</p><p class="tktxt">Workflow and tool choices are all about exposing the right context at the right time.</p></div>
</div>

<!--
Slow down here. Read each point, pause. Then go to Q&A.
-->

---
layout: center
routeAlias: qa
---

# Questions?

<div class="qa">
<div class="srcs">
<h3>Sources</h3>
<p class="small dkl">ADK docs: adk.dev</p>
<p class="small dkl">Why we built ADK 2.0: developers.googleblog.com</p>
<p class="small dkl">ReAct paper: arxiv.org/abs/2210.03629</p>
<p class="small dkl">Sample agent: github.com/adri0/helpdesk-agent</p>
</div>
<figure class="qr">
<img src="/qr-repo.svg" alt="QR code linking to github.com/adri0/helpdesk-agent">
<figcaption>github.com/adri0/helpdesk-agent</figcaption>
</figure>
</div>

<!--
Sources used for this deck (checked Dec 8, 2026): adk.dev/2.0 and adk.dev/graphs (routes, human input, dynamic workflows); developers.googleblog.com/en/why-we-built-adk-20; arxiv.org/abs/2210.03629 (ReAct); pypi.org/project/google-adk.
-->
