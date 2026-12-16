# Helpdesk agent, v6 (section 6: Going to production)

v5 works on a laptop. v6 adds what you need before other people rely on it: an eval set that fails when routing or the policy breaks, a way to expose the helpdesk to agents in other frameworks (A2A), and the commands to deploy it with tracing. The agents themselves are the same as in v5.

```
v6/
├── helpdesk/                     # the v5 agent, unchanged
│   ├── a2a_server.py             # the helpdesk as an A2A server (new)
│   └── ...
├── tests/                        # (new)
│   ├── helpdesk.evalset.json     # five eval cases: expected tool calls and replies
│   ├── test_config.json          # pass thresholds
│   └── test_eval.py              # runs the eval set with pytest
├── scripted_models.py            # the fake models, moved out of trace.py so the eval can use them (new)
├── trace.py                      # the v5 two-visit story
├── pytest.ini
└── requirements.txt              # adds the eval and a2a extras, and pytest
```

## Evaluation

An eval case is a customer message with the expected tool calls (the trajectory) and the expected reply. `tests/helpdesk.evalset.json` has five, one per behaviour worth protecting:

| Case | Message | Expected tool calls |
|---|---|---|
| `order_status` | Where is my order A-1044? | `transfer_to_agent(billing)`, `lookup_order(A-1044)` |
| `cancel_in_transit_refused` | Can I still cancel order A-1044? | `transfer_to_agent(billing)`, `change_order(A-1044, cancel)`, and the reply explains why not |
| `how_to_address` | How do I change my delivery address? | `transfer_to_agent(tech)`, `search_help_articles(...)` |
| `no_article_no_loop` | How to check the product catalog? | `transfer_to_agent(tech)`, `search_help_articles(...)`, then a fallback answer, no transfer back (the loop found with Gemini) |
| `card_number_blocked` | Cancel A-1043 and refund it to my card 4111 … | none: the guardrail answers |

`tests/test_config.json` sets the pass thresholds: `tool_trajectory_avg_score` 1.0 (the tool calls must match exactly) and `response_match_score` 0.5 (ROUGE word overlap with the expected reply, so a real model's wording can vary). Cases that pause for the customer's confirmation stay in `trace.py`, because an eval case can't answer the pause.

| Command | What you get |
|---|---|
| `HELPDESK_OFFLINE=1 pytest tests` | The eval set with the scripted models, no API key. Passes in about 8 seconds. |
| `pytest tests` | The same with Gemini. |
| `PYTHONPATH=. adk eval helpdesk tests/helpdesk.evalset.json --config_file_path tests/test_config.json` | ADK's own eval runner, with Gemini. `PYTHONPATH=.` is needed because the modules import `helpdesk.…` and `adk eval`, unlike `adk run`, doesn't put `v6/` on the path. |
| `adk web` → Eval tab | Run the same eval set from the dev UI, or record new cases from a chat session. |

`adk eval` prints a summary, then each case. Run offline with the scripted models (an agent folder whose `agent.py` imports `helpdesk.agent` and calls `use_scripted_models`), with `--print_detailed_results`:

```
Eval Run Summary
helpdesk:
  Tests passed: 5
  Tests failed: 0
...
Eval Id: no_article_no_loop
Overall Eval Status: PASSED
...
  prompt:                     How to check the product catalog?
  expected_response:          I don't have a help article about that. Please contact our support team.
  actual_response:            I don't have a help article about that. Please contact our support team.
  expected_tool_calls:        transfer_to_agent(
                                agent_name='tech')
                              search_help_articles(
                                query='How to check the product catalog?')
  actual_tool_calls:          transfer_to_agent(
                                agent_name='tech')
                              search_help_articles(
                                query='How to check the product catalog?')
  tool_trajectory_avg_score:  PASSED (1.0)
  response_match_score:       PASSED (1.0)
```

pytest runs with `-s` (set in `pytest.ini`): the MCP server talks over stdin and stdout, and pytest's output capture breaks that connection.

## A2A: the helpdesk as a remote agent

`helpdesk/a2a_server.py` turns the App into an A2A server with `to_a2a`. It builds a `Runner` from the App, so the plugins still run:

```bash
uvicorn helpdesk.a2a_server:a2a_app --port 8001
curl localhost:8001/.well-known/agent-card.json
```

Over A2A, ADK takes the `user_id` only from a caller the server authenticated. Anyone else runs as `A2A_USER_<context_id>`, a new user for every conversation, so `user:language` and past tickets are forgotten between conversations. `a2a_server.py` therefore adds Starlette's `AuthenticationMiddleware`, with a bearer-token table that stands in for the shop's identity provider. Send `Authorization: Bearer demo-token-customer-1` and every conversation runs as `customer-1`:

```bash
curl localhost:8001/ -H 'Authorization: Bearer demo-token-customer-1' -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":"1","method":"message/send","params":{"message":{"role":"user","messageId":"m1","parts":[{"kind":"text","text":"Hi again, how do I change my delivery address?"}]}}}'
```

The agent card lists the helpdesk and its specialists' tools as skills. An excerpt:

```json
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

Verified offline with the scripted models: "Where is my order A-1044?" comes back as a completed task with billing's answer, and "Please cancel order A-1043" comes back in the `input-required` state with the confirmation question, so the pause from v4 carries over to A2A. Another agent, in ADK (`RemoteA2aAgent`) or any other framework, can call the helpdesk this way.

## Deploy and trace

Not run from this repo (they need a Google Cloud project), but this is the command:

```bash
adk deploy cloud_run \
  --project YOUR_PROJECT --region europe-west1 \
  --with_ui --a2a --otel_to_cloud \
  helpdesk
```

- `--with_ui` also deploys the dev UI, `--a2a` adds the A2A endpoint, `--otel_to_cloud` sends OpenTelemetry traces, metrics and logs to Google Cloud.
- The in-memory services lose everything on restart. Point them at real storage with `--session_service_uri` (for example a database) and `--memory_service_uri` (for example Vertex AI Memory Bank).
- `adk deploy agent_engine` and `adk deploy gke` deploy the same folder to Agent Runtime or GKE.
- Locally, `adk web` shows each run's trace (agent, model and tool spans) in its Trace tab.

## Setup

Requires Python 3.11 or later.

```bash
cd v6
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp helpdesk/.env.example helpdesk/.env   # then put your GOOGLE_API_KEY in it
```

`python trace.py --offline`, `adk run helpdesk` and `adk web` work as in v5.

## Notes
- The eval's thresholds are a starting point. With a real model, run each case several times (`--num_runs`) and look at the spread before you tighten `response_match_score`, or switch to an LLM-judged metric such as `final_response_match_v2`.
- Some expected replies contain no dates, because the sample orders' dates move with today's date.
