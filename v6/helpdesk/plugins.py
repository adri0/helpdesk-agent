"""Plugins: the same kind of hooks as callbacks, registered once for every agent."""

import json
from typing import Any

from google.adk.agents.invocation_context import InvocationContext
from google.adk.plugins.base_plugin import BasePlugin
from google.adk.tools.base_tool import BaseTool
from google.adk.tools.tool_context import ToolContext


class ToolAuditPlugin(BasePlugin):
    """Logs every tool call made by any agent in the app, and counts them per run."""

    def __init__(self) -> None:
        super().__init__(name="tool_audit")

    async def before_tool_callback(
        self, *, tool: BaseTool, tool_args: dict[str, Any], tool_context: ToolContext
    ) -> dict | None:
        print(
            f"[tool_audit] {tool_context.agent_name} → {tool.name}({json.dumps(tool_args)})"
        )
        # v5: temp: state lives for this run only and is never saved, so the
        # count starts from zero on every customer message.
        tool_context.state["temp:tool_calls"] = tool_context.state.get("temp:tool_calls", 0) + 1
        return None

    async def after_run_callback(self, *, invocation_context: InvocationContext) -> None:
        count = invocation_context.session.state.get("temp:tool_calls", 0)
        print(f"[tool_audit] {count} tool call(s) in this run")


class SaveToMemoryPlugin(BasePlugin):
    """v5: after every run, store the conversation so later sessions can search it."""

    def __init__(self) -> None:
        super().__init__(name="save_to_memory")

    async def after_run_callback(self, *, invocation_context: InvocationContext) -> None:
        memory = invocation_context.memory_service
        if memory is not None:
            await memory.add_session_to_memory(invocation_context.session)
