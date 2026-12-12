"""v4 of the helpdesk: a workflow decides the steps, LLMs do the judgment.

The graph, in words:
- screen: card numbers are refused before any model sees them.
- classify (LLM) → route_ticket: cancellations and returns go down the
  workflow, everything else goes to the v3 helpdesk coordinator.
- check_order applies the shop's policy in code, based on the order status.
- confirm echoes what will happen and pauses until the customer confirms,
  apply_change cancels the order (with an automatic refund) or opens the
  return, draft_reply (LLM) writes the reply, send_reply shows the answer.
"""

from google.adk import Workflow
from google.adk.apps import App

from helpdesk.nodes import (
    apply_change,
    check_order,
    confirm,
    route_ticket,
    screen,
    send_reply,
)
from helpdesk.plugins import ToolAuditPlugin
from helpdesk.specialists import make_classifier, make_helpdesk, make_reply_writer

classify = make_classifier()  # LLM: what does the customer want?
draft_reply = make_reply_writer()  # LLM: write the reply
helpdesk = make_helpdesk()  # v3 coordinator with billing and tech

root_agent = Workflow(
    name="triage",
    edges=[
        ("START", screen),
        (screen, {"OK": classify, "BLOCKED": send_reply}),
        (classify, route_ticket),
        (route_ticket, {"ORDER_CHANGE": check_order, "OTHER": helpdesk}),
        (check_order, {"POSSIBLE": confirm, "NOT_POSSIBLE": send_reply}),
        (confirm, apply_change),
        (apply_change, {"DONE": draft_reply, "KEPT": send_reply}),
        (draft_reply, send_reply),
    ],
)

app = App(name="helpdesk", root_agent=root_agent, plugins=[ToolAuditPlugin()])
