"""v3 of the helpdesk agent: a coordinator that hands work to specialists."""

import os

from google.adk import Agent
from google.adk.apps import App
from google.adk.tools.agent_tool import AgentTool

from helpdesk.guardrails import block_card_numbers
from helpdesk.plugins import ToolAuditPlugin
from helpdesk.specialists import MODEL, make_billing, make_tech


def make_helpdesk(use_agent_tool: bool = False) -> Agent:
    if use_agent_tool:
        # AgentTool: the coordinator calls a specialist like a function,
        # gets its answer back and stays in charge of the conversation.
        return Agent(
            name="helpdesk",
            model=MODEL,
            instruction=(
                "You are the helpdesk of an online shop. Call the billing or "
                "tech tool with the customer's request, then pass on its "
                "answer to the customer."
            ),
            tools=[AgentTool(make_billing()), AgentTool(make_tech())],
            before_model_callback=block_card_numbers,
            output_key="last_reply",
        )

    # sub_agents: the coordinator's model transfers control to a specialist,
    # which then answers the customer itself.
    return Agent(
        name="helpdesk",
        model=MODEL,
        instruction=(
            "You are the helpdesk of an online shop. Don't answer questions "
            "yourself: transfer each one to the specialist that fits it best. "
            # "Don't answer yourself" left helpdesk no way to end a conversation:
            # when a specialist sent a question back, it transferred it again, and
            # helpdesk and tech passed it back and forth. This gives it a way to
            # finish when no specialist can help.
            "If no specialist fits the question, or a specialist has sent it "
            "back to you, don't transfer it again: answer briefly yourself, "
            "saying that the shop's helpdesk can't help with that."
        ),
        sub_agents=[make_billing(), make_tech()],
        before_model_callback=block_card_numbers,
    )


root_agent = make_helpdesk(use_agent_tool=os.getenv("HELPDESK_AGENT_TOOL") == "1")

app = App(name="helpdesk", root_agent=root_agent, plugins=[ToolAuditPlugin()])
