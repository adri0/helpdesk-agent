"""Tools the helpdesk agent can call."""

import sys
from pathlib import Path

from google.adk.tools.mcp_tool import McpToolset, StdioConnectionParams
from mcp import StdioServerParameters

# A stand-in for the shop's order database.
ORDERS = {
    "A-1042": {
        "status": "shipped",
        "carrier": "DHL",
        "eta": "Dec 12",
        "total_eur": 59.90,
    },
    "A-1043": {
        "status": "processing",
        "carrier": None,
        "eta": "Dec 15",
        "total_eur": 120.00,
    },
}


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


# The help-article knowledge base, as a local MCP server started over stdio.
help_articles = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=[str(Path(__file__).parent / "help_articles_mcp.py")],
        ),
    ),
)


# A stand-in for the payment provider: refunds issued so far.
REFUNDS: dict[str, float] = {}


def issue_refund(order_id: str, amount_eur: float) -> dict:
    """Refund an order. Only the workflow calls this, after the customer confirms."""
    REFUNDS[order_id] = amount_eur
    return {"order_id": order_id, "amount_eur": amount_eur, "status": "refunded"}
