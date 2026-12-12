"""Tools the helpdesk agent can call."""

import sys
from datetime import date, timedelta
from pathlib import Path

from google.adk.tools.mcp_tool import McpToolset, StdioConnectionParams
from google.adk.tools.tool_context import ToolContext
from mcp import StdioServerParameters

# A stand-in for the shop's order database. Dates are relative to today, so
# the 14-day return window behaves the same whenever the demo runs.
_TODAY = date.today()

ORDERS = {
    "A-1042": {
        "status": "delivered",
        "carrier": "DHL",
        "delivered_on": (_TODAY - timedelta(days=6)).isoformat(),
        "total_eur": 59.90,
    },
    "A-1043": {
        "status": "processing",
        "carrier": None,
        "eta": (_TODAY + timedelta(days=4)).isoformat(),
        "total_eur": 120.00,
    },
    "A-1044": {
        "status": "shipped",
        "carrier": "UPS",
        "eta": (_TODAY + timedelta(days=2)).isoformat(),
        "total_eur": 35.50,
    },
}

RETURN_WINDOW_DAYS = 14


def lookup_order(order_id: str) -> dict:
    """Look up the status of a customer's order.

    Args:
        order_id: The order number, like "A-1042".

    Returns:
        The order's status, carrier, estimated delivery date and total,
        or an error if the order does not exist.
    """
    order = ORDERS.get(order_id.strip().upper())
    if order is None:
        return {"error": f"No order found with id {order_id}."}
    else:
        return {"order_id": order_id, **order}


def remember_language(language: str, tool_context: ToolContext) -> dict:
    """Remember the language the customer writes in, for this and future tickets.

    Args:
        language: The language's English name, like "Polish".
    """
    # user: state belongs to the customer, not to this conversation, so the
    # next session starts with it already set.
    tool_context.state["user:language"] = language
    return {"remembered": language}


# The help-article knowledge base, as a local MCP server started over stdio.
help_articles = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=[str(Path(__file__).parent / "help_articles_mcp.py")],
        ),
    ),
)


# Stand-ins for the payment provider and the warehouse system.
REFUNDS: dict[str, float] = {}
RETURNS: dict[str, dict] = {}


def issue_refund(order_id: str, amount_eur: float) -> dict:
    """Refund an order. Never called by a model: only as part of a cancellation."""
    REFUNDS[order_id] = amount_eur
    return {"order_id": order_id, "amount_eur": amount_eur, "status": "refunded"}


def cancel_order(order_id: str) -> dict:
    """Cancel an order that hasn't shipped. The refund follows automatically."""
    order = ORDERS[order_id]
    order["status"] = "cancelled"
    refund = issue_refund(order_id, order["total_eur"])
    return {
        "action": "cancelled",
        "order_id": order_id,
        "refund_eur": refund["amount_eur"],
    }


def create_return(order_id: str) -> dict:
    """Open a return. The warehouse refunds the order when the item arrives."""
    return_id = f"R-{order_id}"
    RETURNS[return_id] = {"order_id": order_id, "status": "awaiting_item"}
    return {
        "action": "return_created",
        "order_id": order_id,
        "return_id": return_id,
        "label_url": f"https://shop.example/returns/{return_id}/label.pdf",
        "refund_eur": ORDERS[order_id]["total_eur"],
    }
