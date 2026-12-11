"""v4 of the helpdesk: a workflow decides the steps, LLMs do the judgment.

The graph, in words:
- screen: card numbers are refused before any model sees them.
- classify (LLM) → route_ticket: refunds go down the workflow,
  everything else goes to the v3 helpdesk coordinator.
- check_refund applies the refund policy in code.
- draft_reply (LLM) writes the reply, approve pauses for a person,
  refund_if_approved issues the refund, send_reply shows the answer.
"""

from google.adk import Workflow
from google.adk.apps import App

from helpdesk.nodes import (
    approve,
    check_refund,
    refund_if_approved,
    route_ticket,
    screen,
    send_reply,
)
from helpdesk.plugins import ToolAuditPlugin
from helpdesk.specialists import make_classifier, make_helpdesk, make_refund_writer

classify = make_classifier()  # LLM: what does the customer want?
draft_reply = make_refund_writer()  # LLM: write the reply
helpdesk = make_helpdesk()  # v3 coordinator with billing and tech

root_agent = Workflow(
    name="triage",
    edges=[
        ("START", screen),
        (screen, {"OK": classify, "BLOCKED": send_reply}),
        (classify, route_ticket),
        (route_ticket, {"REFUND": check_refund, "OTHER": helpdesk}),
        (check_refund, {"ELIGIBLE": draft_reply, "NOT_ELIGIBLE": send_reply}),
        (draft_reply, approve, refund_if_approved, send_reply),
    ],
)

app = App(name="helpdesk", root_agent=root_agent, plugins=[ToolAuditPlugin()])
