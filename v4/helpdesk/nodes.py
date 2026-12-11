"""The code steps of the refund workflow.

Each function is a workflow node. Its `node_input` is the output of the node
before it, and what it returns (or yields) is its own output. Steps whose
order is known, and rules that must always hold, live here as plain code.
"""

from google.adk import Context, Event
from google.adk.events import RequestInput
from pydantic import BaseModel, Field

from helpdesk.guardrails import looks_like_card_number
from helpdesk.specialists import Ticket
from helpdesk.tools import ORDERS, issue_refund

CARD_REFUSAL = (
    "For your security, please don't send card numbers here. "
    "I can help with your order using just the order number."
)


def _customer_message(ctx: Context) -> str:
    parts = ctx.user_content.parts if ctx.user_content else []
    return " ".join(p.text or "" for p in parts)


def screen(ctx: Context):
    """Guardrail as the first node: card numbers never reach any model."""
    message = _customer_message(ctx)
    if looks_like_card_number(message):
        return Event(route="BLOCKED", output=CARD_REFUSAL)
    return Event(route="OK", output=message)


def route_ticket(ctx: Context, node_input: Ticket):
    """Send refunds down the workflow, everything else to the v3 helpdesk."""
    if node_input.category == "refund":
        return Event(route="REFUND", output=node_input)
    return Event(route="OTHER", output=_customer_message(ctx))


def check_refund(ctx: Context, node_input: Ticket):
    """The refund policy, in code: only shipped orders, refunded in full."""
    order = ORDERS.get((node_input.order_id or "").strip().upper())
    if order is None:
        return Event(
            route="NOT_ELIGIBLE",
            output="I can look into a refund for you: what's your order number?",
        )
    if order["status"] != "shipped":
        return Event(
            route="NOT_ELIGIBLE",
            output=(
                f"Order {node_input.order_id} hasn't shipped yet, so there's "
                "nothing to refund. You can cancel it from My orders instead."
            ),
        )
    refund = {"order_id": node_input.order_id, "amount_eur": order["total_eur"]}
    ctx.state["refund"] = refund  # shared with the nodes after the approval
    return Event(route="ELIGIBLE", output=refund)


class RefundDecision(BaseModel):
    """What a staff member answers to an approval request."""

    approved: bool
    reviewer: str = Field(description="Who made the decision")


def approve(ctx: Context, node_input: str):
    """Tell the customer the refund is under review, then pause for a staff decision.

    The pause is stored in the session. It is NOT a question for the customer:
    the app that talks to customers must not show it to them. A back-office
    tool finds the pending request in the session and answers it (see the
    staff_review() function in trace.py). The answer becomes this node's output.
    """
    refund = ctx.state["refund"]
    yield Event(
        message=(
            f"Thanks! Your refund of {refund['amount_eur']:.2f} EUR for order "
            f"{refund['order_id']} is waiting for a colleague's approval. "
            "We'll get back to you shortly."
        )
    )
    yield RequestInput(
        message=(
            f"[Staff approval] Refund {refund['amount_eur']:.2f} EUR for order "
            f"{refund['order_id']}? Reply that will be sent: {node_input}"
        ),
        payload=refund,
        response_schema=RefundDecision,
    )


def refund_if_approved(ctx: Context, node_input: RefundDecision):
    """Issue the refund only if a staff member approved it."""
    refund = ctx.state["refund"]
    if not node_input.approved:
        return Event(
            output=(
                f"Sorry, we couldn't approve the refund for order {refund['order_id']}. "
                "A colleague will email you with the details."
            ),
            state={"refund_status": "rejected", "refund_reviewer": node_input.reviewer},
        )
    result = issue_refund(refund["order_id"], refund["amount_eur"])
    return Event(
        output=ctx.state["draft_reply"],
        state={"refund_status": result["status"], "refund_reviewer": node_input.reviewer},
    )


def send_reply(node_input: str):
    """The single exit of the refund path: show the text to the customer."""
    return Event(message=node_input, state={"last_reply": node_input})
