"""v5 of the helpdesk: it remembers returning customers.

The agents and the change_order workflow are the same as in v4. What's new is
where things are kept:
- user:language in state: the customer's language, carried to every later
  session (remember_language sets it, the instructions read it).
- Memory: SaveToMemoryPlugin stores each conversation, and billing searches
  past tickets with load_memory.
- temp:tool_calls: a per-run counter in ToolAuditPlugin, gone after the run.
"""

from google.adk.apps import App

from helpdesk.plugins import SaveToMemoryPlugin, ToolAuditPlugin
from helpdesk.specialists import make_helpdesk

root_agent = make_helpdesk()

app = App(
    name="helpdesk",
    root_agent=root_agent,
    plugins=[ToolAuditPlugin(), SaveToMemoryPlugin()],
)
