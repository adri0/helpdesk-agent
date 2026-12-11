"""The code steps of the refund workflow.

Each function is a workflow node. Its `node_input` is the output of the node
before it, and what it returns (or yields) is its own output. Steps whose
order is known, and rules that must always hold, live here as plain code.
"""

from google.adk import Context, Event
from google.adk.events import RequestInput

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
    refund = {
        "order_id": node_input.order_id,
        "amount_eur": order["total_eur"],
        "carrier": order["carrier"],
    }
    ctx.state["refund"] = refund  # shared with the nodes after the confirmation
    return Event(route="ELIGIBLE", output=refund)


def confirm(ctx: Context, node_input: dict):
    """Echo the order details and pause until the customer confirms.

    The customer can only confirm what check_refund already allowed: the
    policy and the amount were decided in code. The reply becomes this
    node's output.
    """
    yield RequestInput(
        message=(
            f"Order {node_input['order_id']} shipped with {node_input['carrier']} "
            f"and cost {node_input['amount_eur']:.2f} EUR. I can refund the full "
            "amount to your original payment method. Shall I go ahead? (yes/no)"
        ),
        payload=node_input,
    )


def refund_if_confirmed(ctx: Context, node_input: str):
    """Issue the refund only on an explicit yes."""
    refund = ctx.state["refund"]
    if str(node_input).strip().lower() not in ("yes", "y"):
        return Event(
            route="CANCELLED",
            output=f"No problem, I won't refund order {refund['order_id']}.",
            state={"refund_status": "cancelled"},
        )
    result = issue_refund(refund["order_id"], refund["amount_eur"])
    return Event(route="REFUNDED", output=result, state={"refund_status": result["status"]})


def send_reply(node_input: str):
    """The single exit of the refund path: show the text to the customer."""
    return Event(message=node_input, state={"last_reply": node_input})
