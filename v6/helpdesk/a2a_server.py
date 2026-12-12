"""Expose the helpdesk over A2A, so agents in other frameworks can call it.

    uvicorn helpdesk.a2a_server:a2a_app --port 8001

The agent card is served at http://localhost:8001/.well-known/agent-card.json.
`adk deploy cloud_run --a2a` does the same on Cloud Run.
"""

from google.adk import Runner
from google.adk.a2a.utils.agent_to_a2a import to_a2a
from google.adk.memory import InMemoryMemoryService
from google.adk.sessions import InMemorySessionService

from helpdesk.agent import app

# A Runner built from the App keeps its plugins (tool audit, save to memory);
# to_a2a(root_agent) on its own would skip them.
runner = Runner(
    app=app,
    session_service=InMemorySessionService(),
    memory_service=InMemoryMemoryService(),
)

a2a_app = to_a2a(app.root_agent, port=8001, runner=runner)
