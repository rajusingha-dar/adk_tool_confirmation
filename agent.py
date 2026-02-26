# agent.py
#
# Agent with two tools demonstrating both confirmation types:
#
#   1. send_email  → Boolean confirmation  (FunctionTool with require_confirmation=True)
#   2. delete_file → Advanced confirmation (tool_context.request_confirmation inside the tool)

from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

from tools.send_email import send_email
from tools.delete_file import delete_file

agent = LlmAgent(
    name="ConfirmationDemoAgent",
    model="openai/gpt-4o-mini",
    instruction=(
        "You are a helpful assistant. "
        "You have tools to send emails and delete files. "
        "When the user asks you to send an email or delete a file, "
        "IMMEDIATELY call the appropriate tool with the provided details. "
        "Do NOT ask the user for confirmation yourself — the tool handles that. "
        "Just call the tool right away."
    ),
    tools=[
        # Boolean confirmation — just wrap with FunctionTool + require_confirmation=True
        FunctionTool(send_email, require_confirmation=True),

        # Advanced confirmation — the confirmation logic is INSIDE the tool itself
        delete_file,
    ],
)