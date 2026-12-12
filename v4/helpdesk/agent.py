"""v4 of the helpdesk: v3's team, plus a workflow for changing orders.

The coordinator and its specialists are the same as in v3. What's new is that
billing can now cancel orders and start returns. Those steps change real orders
and move money, so they don't run as free LLM tool calls: billing calls the
change_order workflow, where code applies the policy and the customer confirms
before anything changes. The LLM decides what the customer wants; the workflow
decides what is allowed and does it.
"""

from google.adk.apps import App

from helpdesk.plugins import ToolAuditPlugin
from helpdesk.specialists import make_helpdesk

root_agent = make_helpdesk()

app = App(name="helpdesk", root_agent=root_agent, plugins=[ToolAuditPlugin()])
