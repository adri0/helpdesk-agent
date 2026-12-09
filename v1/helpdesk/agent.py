"""v1 of the helpdesk agent: one instruction, one model, one tool."""

from google.adk import Agent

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


root_agent = Agent(
    name="helpdesk",
    model="gemini-3.5-flash",
    description="Answers customer questions about their orders.",
    instruction=(
        "You are the helpdesk of an online shop. "
        "When a customer asks about an order, call lookup_order with the "
        "order number and answer in one or two friendly sentences. "
        "If they give no order number, ask for it."
    ),
    tools=[lookup_order],
    output_key="last_reply",  # the final answer is saved to session state
)
