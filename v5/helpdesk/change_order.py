"""The change_order workflow: cancel an order or start a return, by the rules.

billing calls it like any other tool (an Agent wraps a Workflow in its tools as
a NodeTool). Inside, the steps run in a fixed order: code applies the shop's
policy, the customer confirms, and only then does anything change. Its output
goes back to billing as the tool result, and billing writes the reply.
"""

from datetime import date
from typing import Literal

from google.adk import Context, Event, Workflow
from google.adk.events import RequestInput
from pydantic import BaseModel, Field

from helpdesk.tools import ORDERS, RETURN_WINDOW_DAYS, cancel_order, create_return


class OrderChange(BaseModel):
    """The tool's arguments, which billing's model fills in."""

    order_id: str = Field(description='The order number, like "A-1042"')
    action: Literal["cancel", "return"] = Field(
        description="cancel an order that hasn't shipped, or return a delivered one"
    )


def check_order(ctx: Context, node_input: OrderChange):
    """The shop's policy, in code: what can happen depends on the order status.

    - processing: it can be cancelled, and the refund is automatic
    - delivered within 14 days: a return can be started
    - shipped (in transit), or delivered longer ago: not possible
    """
    order_id = node_input.order_id.strip().upper()
    order = ORDERS.get(order_id)
    if order is None:
        return _not_possible(f"There is no order {order_id}.")

    if order["status"] == "processing":
        change = {"action": "cancel", "order_id": order_id, "amount_eur": order["total_eur"]}
    elif order["status"] == "shipped":
        return _not_possible(
            f"Order {order_id} is already on its way with {order['carrier']} "
            f"(arriving {order['eta']}), so it can't be cancelled. Once it "
            f"arrives, it can be returned within {RETURN_WINDOW_DAYS} days."
        )
    elif order["status"] == "delivered":
        days = (date.today() - date.fromisoformat(order["delivered_on"])).days
        if days > RETURN_WINDOW_DAYS:
            return _not_possible(
                f"Order {order_id} was delivered {days} days ago, so the "
                f"{RETURN_WINDOW_DAYS}-day return window has closed."
            )
        change = {
            "action": "return",
            "order_id": order_id,
            "amount_eur": order["total_eur"],
            "delivered_on": order["delivered_on"],
        }
    else:
        return _not_possible(f"Order {order_id} is {order['status']}.")

    if node_input.action == "cancel" and change["action"] == "return":
        change["note"] = "Delivered orders can't be cancelled, so this is a return."
    ctx.state["order_change"] = change  # shared with the nodes after the confirmation
    return Event(route="POSSIBLE", output=change)


def _not_possible(reason: str) -> Event:
    return Event(route="NOT_POSSIBLE", output={"outcome": "not_possible", "reason": reason})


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
            output={"outcome": "kept", "order_id": change["order_id"]},
            state={"order_change_status": "declined"},
        )
    if change["action"] == "cancel":
        result = cancel_order(change["order_id"])  # refunds automatically
    else:
        result = create_return(change["order_id"])
    return Event(output={"outcome": "done", **result}, state={"order_change_status": result["action"]})


def report(node_input: dict):
    """The workflow's single exit: its output is the tool result billing gets back."""
    return Event(output=node_input)


change_order = Workflow(
    name="change_order",
    description=(
        "Cancel an order or start a return. Checks the shop's policy and asks "
        "the customer to confirm before changing anything."
    ),
    input_schema=OrderChange,
    edges=[
        ("START", check_order),
        (check_order, {"POSSIBLE": confirm, "NOT_POSSIBLE": report}),
        (confirm, apply_change),
        (apply_change, report),
    ],
)
