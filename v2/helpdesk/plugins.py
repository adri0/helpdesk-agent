"""Plugins: the same kind of hooks as callbacks, registered once for every agent."""

import json
from typing import Any

from google.adk.plugins.base_plugin import BasePlugin
from google.adk.tools.base_tool import BaseTool
from google.adk.tools.tool_context import ToolContext


class ToolAuditPlugin(BasePlugin):
    """Logs every tool call made by any agent in the app."""

    def __init__(self) -> None:
        super().__init__(name="tool_audit")

    async def before_tool_callback(
        self, *, tool: BaseTool, tool_args: dict[str, Any], tool_context: ToolContext
    ) -> dict | None:
        print(f"  [tool_audit] {tool_context.agent_name} → {tool.name}({json.dumps(tool_args)})")
        return None  # only log: let the tool run
