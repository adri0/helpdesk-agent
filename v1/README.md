# Helpdesk agent, v1 (section 1: Anatomy of an ADK agent)

The first version of the talk's sample agent. It is one agent with one instruction, one model and one tool. It answers "Where is my order A-1042?" by calling `lookup_order`. Later versions build on it.

```
v1/
├── helpdesk/
│   ├── __init__.py      # lets `adk run` / `adk web` find the agent
│   ├── agent.py         # the agent: this is the code slide
│   ├── tools.py         # lookup_order and the stand-in order data
│   └── .env.example     # copy to .env and add a Gemini API key
├── trace.py             # runs one message and prints every Event
└── requirements.txt     # google-adk 2.x (tested with 2.16.0)
```

## Setup

Requires Python 3.11 or later.

```bash
cd v1
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp helpdesk/.env.example helpdesk/.env   # then put your GOOGLE_API_KEY in it
```

## Run it

| Command | What you get |
|---|---|
| `python trace.py --offline` | Runs with a scripted fake model, so no API key is needed. Everything except the model is real ADK: Runner, tool call, Events, state. Good for rehearsing and as a demo fallback. |
| `python trace.py` | The same trace with Gemini. |
| `python trace.py "Where is my order A-1043?"` | Any other message. |
| `adk run helpdesk` | Chat in the terminal. |
| `adk web` (from `v1/`) | Dev UI at http://localhost:8000. Pick `helpdesk`, send a message, and open the Events tab. |

## What the trace shows (verified with `--offline`, google-adk 2.16.0)

```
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

Session state after the run: {"last_reply": "Good news: ..."}
Events stored in the session: 4
```

This is the main message of section 1:
- One user message produces **four Events**: the user's message, the model asking for a tool, the tool's result, and the final answer.
- The model call and the tool call happen in a loop that the Runner drives.
- `output_key` turns the final answer into a **`state_delta`** on the last Event. State changes always travel on Events like this.
- The session is the event log plus the state built from it.

## Notes
- The model is `gemini-3.5-flash`. To use another provider, change `model` in `agent.py` (for example, through LiteLLM).
- `ORDERS` in `tools.py` is a stand-in for a real database. In v2 the tools grow (MCP knowledge base), and a guardrail callback is added.
