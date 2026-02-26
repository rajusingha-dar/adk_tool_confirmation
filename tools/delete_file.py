# tools/delete_file.py
#
# DEMO 2 — Advanced Confirmation
#
# Scenario: Agent wants to delete a file.
# Before deleting, it pauses and asks you:
#   "Please confirm — also tell me: should I create a backup first?"
#
# How it works:
#   - Tool checks tool_context.tool_confirmation on every call
#   - First call: tool_confirmation is None → we call request_confirmation()
#     and return early with a "waiting" status
#   - ADK pauses the agent, sends the hint + payload structure to the user
#   - User replies with their response (confirmed + backup preference)
#   - ADK calls the tool AGAIN with the same args
#   - Second call: tool_confirmation is populated → we read the response and proceed

from google.adk.tools import ToolContext


def delete_file(filename: str, tool_context: ToolContext) -> dict:
    """
    Deletes a file. Requires advanced confirmation before proceeding.
    User can also specify whether a backup should be made.

    Args:
        filename: Name of the file to delete.
        tool_context: Injected by ADK.

    Returns:
        A dict with the result.
    """

    # ── Check if we already have a confirmation response ──────────────────────
    tool_confirmation = tool_context.tool_confirmation

    if not tool_confirmation:
        # ── FIRST CALL: No confirmation yet — pause and ask the user ──────────
        print(f"\n[DELETE FILE TOOL] No confirmation yet — requesting...")

        tool_context.request_confirmation(
            hint=(
                f"The agent wants to delete '{filename}'. "
                f"Please confirm and indicate if a backup should be made first."
            ),
            payload={
                "confirmed": False,       # user should set this to True to proceed
                "create_backup": False,   # user can set this to True for a backup
            },
        )

        # Return a waiting status — tool is paused here
        return {"status": "waiting", "message": "Awaiting your confirmation."}

    # ── SECOND CALL: Confirmation response has arrived ─────────────────────────
    # ADK stores the user's response in tool_confirmation.payload
    # Defensive handling: payload could be a dict or None
    payload = tool_confirmation.payload

    print(f"\n[DELETE FILE TOOL] Raw confirmation payload: {payload}")

    if payload is None:
        confirmed     = False
        create_backup = False
    elif isinstance(payload, dict):
        confirmed     = payload.get("confirmed", False)
        create_backup = payload.get("create_backup", False)
    else:
        confirmed     = False
        create_backup = False

    print(f"\n[DELETE FILE TOOL] Confirmation received!")
    print(f"  confirmed     : {confirmed}")
    print(f"  create_backup : {create_backup}")

    if not confirmed:
        return {"status": "cancelled", "message": "Deletion was cancelled by user."}

    # Simulate backup
    if create_backup:
        print(f"[DELETE FILE TOOL] Creating backup of '{filename}'...")

    # Simulate actual deletion
    print(f"[DELETE FILE TOOL] Deleting '{filename}'...")

    return {
        "status": "deleted",
        "filename": filename,
        "backup_created": create_backup,
    }