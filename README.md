# Helpdesk agent

A support-ticket helpdesk agent built with [Google ADK](https://adk.dev), one version at a time, as the running example for [PyData Warsaw #37 talk](https://www.meetup.com/pydata-warsaw/events/317669696/).

| Version | What it adds | Concept |
|---|---|---|
| [v1](v1/) | One agent, one tool (`lookup_order`) | Anatomy of an ADK agent: Agent, Runner, Events, State |
| [v2](v2/) | Help articles over MCP, a card-number guardrail, a tool-audit plugin | Giving the agent capabilities: tools, MCP, callbacks, plugins |
| [v3](v3/) | A `helpdesk` coordinator with `billing` and `tech` specialists, wired as sub_agents or as AgentTools | Composing agents with an LLM: transfer vs AgentTool |
| [v4](v4/) | `billing` gets a `change_order` Workflow as a tool: customers cancel orders or start returns, code applies the policy by order status, and the customer confirms before anything changes | Composing agents with code: Workflow as a tool, routes, state, human in the loop |
| [v5](v5/) | Remembers returning customers: their language in `user:` state, past tickets in Memory (`load_memory`), a per-run `temp:` counter | State and memory: state prefixes, Memory, plugins |
| [v6](v6/) | An eval set run by pytest or `adk eval`, the helpdesk as an A2A server, and the deploy command with tracing | Going to production: evaluation, A2A, deployment, tracing |

The talk's slides are in [slides/](slides/), built with Slidev.

## Gemini API key

Every version runs on Gemini, so you need a Gemini API key. (Each version's `trace.py --offline` runs with a scripted model and needs no key.)

1. Go to [Google AI Studio](https://aistudio.google.com/apikey) and sign in with a Google account.
2. Click **Create API key**, pick or create a Google Cloud project, and copy the key. The free tier is enough for the demos.
3. In the version you want to run, copy the example env file and paste the key into it:

   ```bash
   cd v1                                    # or v2 … v6
   cp helpdesk/.env.example helpdesk/.env
   ```

   ```bash
   # helpdesk/.env
   GOOGLE_API_KEY=your-key-here
   ```

Each version reads its own `vN/helpdesk/.env`, so repeat step 3 for every version you run. `adk run`, `adk web` and `trace.py` load it automatically. `.env` is in `.gitignore`, so the key is never committed.

To use Vertex AI on Google Cloud instead of an API key, set `GOOGLE_GENAI_USE_VERTEXAI=TRUE`, `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION` in the same file; `.env.example` has them commented out.
