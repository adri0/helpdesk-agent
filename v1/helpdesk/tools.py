"""Tools the helpdesk agent can call."""

# A stand-in for the shop's order database.
ORDERS = {
    "A-1042": {"status": "shipped", "carrier": "DHL", "eta": "Dec 12", "total_eur": 59.90},
    "A-1043": {"status": "processing", "carrier": None, "eta": "Dec 15", "total_eur": 120.00},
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
    return {"order_id": order_id, **order}
