"""Expose the helpdesk over A2A, so agents in other frameworks can call it.

    uvicorn helpdesk.a2a_server:a2a_app --port 8001

The agent card is served at http://localhost:8001/.well-known/agent-card.json.
`adk deploy cloud_run --a2a` does the same on Cloud Run.
"""

from google.adk import Runner
from google.adk.a2a.utils.agent_to_a2a import to_a2a
from google.adk.memory import InMemoryMemoryService
from google.adk.sessions import InMemorySessionService
from starlette.authentication import (
    AuthCredentials,
    AuthenticationBackend,
    SimpleUser,
)
from starlette.middleware.authentication import AuthenticationMiddleware

from helpdesk.agent import app

# A Runner built from the App keeps its plugins (tool audit, save to memory);
# to_a2a(root_agent) on its own would skip them.
runner = Runner(
    app=app,
    session_service=InMemorySessionService(),
    memory_service=InMemoryMemoryService(),
)

a2a_app = to_a2a(app.root_agent, port=8001, runner=runner)


# Who is calling? ADK keys user: state and memory by user_id, and over A2A it
# only takes a user_id from a caller the server authenticated. Anyone else runs
# as A2A_USER_<context_id>: a new user for every conversation, so the
# customer's language and past tickets are forgotten between conversations.
# A stand-in for the shop's identity provider: bearer token -> customer id.
CUSTOMER_TOKENS = {
    "demo-token-customer-1": "customer-1",
}


class BearerTokenAuth(AuthenticationBackend):
    async def authenticate(self, conn):
        scheme, _, token = conn.headers.get("Authorization", "").partition(" ")
        customer_id = CUSTOMER_TOKENS.get(token) if scheme.lower() == "bearer" else None
        if customer_id is None:
            return None  # anonymous: one user per conversation, as before
        return AuthCredentials(["authenticated"]), SimpleUser(customer_id)


a2a_app.add_middleware(AuthenticationMiddleware, backend=BearerTokenAuth())
