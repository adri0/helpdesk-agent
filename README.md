# Helpdesk agent

A support-ticket helpdesk agent built with [Google ADK](https://adk.dev) 2.x, one version at a time, as the running example for a talk on ADK.

| Version | What it adds | Concept |
|---|---|---|
| [v1](v1/) | One agent, one tool (`lookup_order`) | Anatomy of an ADK agent: Agent, Runner, Events, State |
| [v2](v2/) | Help articles over MCP, a card-number guardrail, a tool-audit plugin | Giving the agent capabilities: tools, MCP, callbacks, plugins |
| [v3](v3/) | A `helpdesk` coordinator with `billing` and `tech` specialists, wired as sub_agents or as AgentTools | Composing agents with an LLM: transfer vs AgentTool |
| [v4](v4/) | `billing` gets a `change_order` Workflow as a tool: customers cancel orders or start returns, code applies the policy by order status, and the customer confirms before anything changes | Composing agents with code: Workflow as a tool, routes, state, human in the loop |
| [v5](v5/) | Remembers returning customers: their language in `user:` state, past tickets in Memory (`load_memory`), a per-run `temp:` counter | State and memory: state prefixes, Memory, plugins |
| [v6](v6/) | An eval set run by pytest or `adk eval`, the helpdesk as an A2A server, and the deploy command with tracing | Going to production: evaluation, A2A, deployment, tracing |

The talk's slides are in [slides/](slides/), built with Slidev.
