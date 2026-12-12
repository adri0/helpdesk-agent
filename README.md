# Helpdesk agent

A support-ticket helpdesk agent built with [Google ADK](https://adk.dev) 2.x, one version at a time, as the running example for a talk on ADK.

| Version | What it adds | Concept |
|---|---|---|
| [v1](v1/) | One agent, one tool (`lookup_order`) | Anatomy of an ADK agent: Agent, Runner, Events, State |
| [v2](v2/) | Help articles over MCP, a card-number guardrail, a tool-audit plugin | Giving the agent capabilities: tools, MCP, callbacks, plugins |
| [v3](v3/) | A `helpdesk` coordinator with `billing` and `tech` specialists, wired as sub_agents or as AgentTools | Composing agents with an LLM: transfer vs AgentTool |
| [v4](v4/) | A `triage` Workflow in front: customers cancel orders or start returns, code applies the policy by order status, the customer confirms before anything changes, other messages go to the v3 coordinator | Composing agents with code: Workflow, routes, state, human in the loop |

Later versions (memory, production) will be added as the talk develops.

The talk's slides are in [slides/](slides/), built with Slidev.
