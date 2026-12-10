"""A tiny MCP server with the shop's help articles.

The agent starts it as a subprocess and talks to it over stdio, so nothing
is hosted. Any other MCP server (local or remote) plugs in the same way.

Run it on its own to check it starts:  python help_articles_server.py
"""

from mcp.server.mcpserver import MCPServer

ARTICLES = [
    {
        "title": "Changing your delivery address",
        "body": "You can change the address until the order ships: open "
                "My orders, pick the order and choose Edit address.",
    },
    {
        "title": "Returns and refunds",
        "body": "Items can be returned within 30 days. Refunds reach your "
                "original payment method 5 to 7 days after we receive the item.",
    },
    {
        "title": "Resetting your password",
        "body": "Choose Forgot password on the sign-in page and follow the "
                "link we email you. The link is valid for one hour.",
    },
]

server = MCPServer(name="help-articles")


@server.tool()
def search_help_articles(query: str) -> list[dict]:
    """Search the shop's help articles.

    Args:
        query: A few keywords describing the customer's question,
            like "change delivery address".

    Returns:
        The matching articles, each with a title and body.
    """
    words = {w for w in query.lower().split() if len(w) > 3}
    return [
        a for a in ARTICLES
        if words & set((a["title"] + " " + a["body"]).lower().split())
    ]


if __name__ == "__main__":
    server.run(transport="stdio")
