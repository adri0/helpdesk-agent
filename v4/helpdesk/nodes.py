"""The code steps of the cancel-and-return workflow.

Each function is a workflow node. Its `node_input` is the output of the node
before it, and what it returns (or yields) is its own output. Steps whose
order is known, and rules that must always hold, live here as plain code.
"""

from datetime import date

from google.adk import Context, Event
from google.adk.events import RequestInput

from helpdesk.guardrails import looks_like_card_number
from helpdesk.specialists import Ticket
from helpdesk.tools import ORDERS, RETURN_WINDOW_DAYS, cancel_order, create_return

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
    """Send cancellations and returns down the workflow, everything else to v3."""
    if node_input.category in ("cancel", "return"):
        return Event(route="ORDER_CHANGE", output=node_input)
    return Event(route="OTHER", output=_customer_message(ctx))


def check_order(ctx: Context, node_input: Ticket):
    """The shop's policy, in code: what can happen depends on the order status.

    - processing: it can be cancelled, and the refund is automatic
    - delivered within 30 days: a return can be started
    - shipped (in transit), or delivered longer ago: not possible here
    """
    order_id = (node_input.order_id or "").strip().upper()
    order = ORDERS.get(order_id)
    if order is None:
        return Event(route="NOT_POSSIBLE", output="Sure, which order is it? Please send the order number.")

    if order["status"] == "processing":
        change = {"action": "cancel", "order_id": order_id, "amount_eur": order["total_eur"]}
    elif order["status"] == "shipped":
        return Event(
            route="NOT_POSSIBLE",
            output=(
                f"Order {order_id} is already on its way with {order['carrier']} "
                f"(arriving {order['eta']}), so it can't be cancelled anymore. Once "
                f"it arrives, you can return it within {RETURN_WINDOW_DAYS} days."
            ),
        )
    elif order["status"] == "delivered":
        days = (date.today() - date.fromisoformat(order["delivered_on"])).days
        if days > RETURN_WINDOW_DAYS:
            return Event(
                route="NOT_POSSIBLE",
                output=(
                    f"Order {order_id} was delivered {days} days ago, so the "
                    f"{RETURN_WINDOW_DAYS}-day return window has closed."
                ),
            )
        change = {
            "action": "return",
            "order_id": order_id,
            "amount_eur": order["total_eur"],
            "delivered_on": order["delivered_on"],
        }
    else:
        return Event(route="NOT_POSSIBLE", output=f"Order {order_id} is {order['status']}.")

    ctx.state["order_change"] = change  # shared with the nodes after the confirmation
    return Event(route="POSSIBLE", output=change)


def confirm(ctx: Context, node_input: dict):
    """Echo what will happen and pause until the customer confirms.

    The customer can only confirm what check_order already allowed: the policy
    and the amount were decided in code. The answer becomes this node's output.
    """
    if node_input["action"] == "cancel":
        question = (
            f"Order {node_input['order_id']} ({node_input['amount_eur']:.2f} EUR) "
            "hasn't shipped yet. I can cancel it and refund the full amount to "
            "your original payment method. Shall I go ahead? (yes/no)"
        )
    else:
        question = (
            f"Order {node_input['order_id']} was delivered on {node_input['delivered_on']}. "
            "I can start a return: you'll get a prepaid return label, and we "
            f"refund {node_input['amount_eur']:.2f} EUR once the item reaches our "
            "warehouse. Shall I go ahead? (yes/no)"
        )
    yield RequestInput(message=question, payload=node_input)


def apply_change(ctx: Context, node_input: str):
    """Cancel the order or open the return, only on an explicit yes."""
    change = ctx.state["order_change"]
    if str(node_input).strip().lower() not in ("yes", "y"):
        return Event(
            route="KEPT",
            output=f"No problem, order {change['order_id']} stays as it is.",
            state={"order_change_status": "declined"},
        )
    if change["action"] == "cancel":
        result = cancel_order(change["order_id"])  # refunds automatically
    else:
        result = create_return(change["order_id"])
    return Event(route="DONE", output=result, state={"order_change_status": result["action"]})


def send_reply(node_input: str):
    """The single exit of the workflow's own paths: show the text to the customer."""
    return Event(message=node_input, state={"last_reply": node_input})
