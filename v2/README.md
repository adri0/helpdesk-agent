# Helpdesk agent, v2 (section 2: Giving the agent capabilities)

v1 plus three additions: a help-article knowledge base served over MCP, a guardrail callback that stops card numbers before they reach the model, and a plugin that logs every tool call.

```
v2/
├── helpdesk/
│   ├── __init__.py
│   ├── agent.py                  # the agent and the App: this is the code slide
│   ├── tools.py                  # lookup_order and the help_articles McpToolset (new)
│   ├── help_articles_mcp.py      # a tiny local MCP server (new)
│   ├── guardrails.py             # block_card_numbers callback (new)
│   ├── plugins.py                # ToolAuditPlugin (new)
│   └── .env.example
├── trace.py                      # runs example messages and prints every Event
└── requirements.txt              # google-adk[mcp] 2.x (tested with 2.16.0)
```

## What changed since v1

| Addition | Where | Concept |
|---|---|---|
| `search_help_articles` from an MCP server | `help_articles_mcp.py`, `McpToolset` in `tools.py` | MCP tools plug in next to function tools, and the agent uses them the same way. |
| `block_card_numbers` | `guardrails.py`, `before_model_callback` in `agent.py` | A callback runs before every model call of one agent. Returning a response skips the model. |
| `ToolAuditPlugin` | `plugins.py`, `App(plugins=[...])` in `agent.py` | A plugin has the same kind of hooks, but applies to every agent in the app. |

The MCP server is local and started by the agent itself as a subprocess over stdio, so nothing is hosted. A remote MCP server would only change `connection_params` (for example `StreamableHTTPConnectionParams` with a URL).

`agent.py` now also defines `app = App(...)`. `adk run` and `adk web` use `app` when it exists, which is how the plugin gets registered.

## Setup

Requires Python 3.11 or later.

```bash
cd v2
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp helpdesk/.env.example helpdesk/.env   # then put your GOOGLE_API_KEY in it
```

## Run it

| Command | What you get |
|---|---|
| `python trace.py --offline` | The three example messages with a scripted fake model, no API key needed. The MCP server, callback, plugin, Events and state are all real. |
| `python trace.py` | The same three messages with Gemini. |
| `python trace.py "How do I reset my password?"` | Any other message. |
| `adk run helpdesk` | Chat in the terminal. |
| `adk web` (from `v2/`) | Dev UI at http://localhost:8000. |

## What the trace shows (verified with `--offline`, google-adk 2.16.0)

```
USER: Where is my order A-1042?

Event 1 · author=user
  text          Where is my order A-1042?

Event 2 · author=helpdesk
  tool call     lookup_order({"order_id": "A-1042"})
  [tool_audit] helpdesk → lookup_order({"order_id": "A-1042"})

Event 3 · author=helpdesk
  tool result   {"order_id": "A-1042", "status": "shipped", ...}

Event 4 · author=helpdesk
  text          Order A-1042 has shipped and should arrive by Dec 12.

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

USER: Please charge my card 4111 1111 1111 1111 for order A-1043.

Event 1 · author=user
  text          Please charge my card 4111 1111 1111 1111 for order A-1043.

Event 2 · author=helpdesk
  text          For your security, please don't send card numbers here. I can help with your order using just the order number.
```

This is the main message of section 2:
- The function tool and the MCP tool produce the same kind of Events: a tool call followed by a tool result. The agent doesn't care where a tool comes from.
- The MCP result comes back as MCP content (text), which the model reads like any other tool result.
- The third message never reaches the model: the callback returned its own response, so there is no tool call and only one reply Event.
- The `[tool_audit]` lines come from the plugin, which runs for every tool call without being attached to the agent.

## Notes
- `4111 1111 1111 1111` is a standard test card number, not a real card.
- ADK 2.16 installs MCP 2.x, where FastMCP is renamed `MCPServer` (`from mcp.server.mcpserver import MCPServer`). Many tutorials still show the 1.x name.
