# tools/send_email.py
#
# DEMO 1 — Boolean Confirmation (simplest form)
#
# Scenario: Agent wants to send an email on your behalf.
# Before actually sending, it MUST ask you: "Are you sure? yes/no"
#
# How it works:
#   - The tool function is just a normal function
#   - We wrap it with FunctionTool(require_confirmation=True)
#   - ADK automatically pauses before running the tool and asks for yes/no
#   - If YES → tool runs normally
#   - If NO  → tool is skipped, agent is told it was declined


def send_email(to: str, subject: str, body: str) -> dict:
    """
    Sends an email. Requires user confirmation before sending.

    Args:
        to: Recipient email address.
        subject: Email subject line.
        body: Email body text.

    Returns:
        A dict with the result.
    """
    # In real life this would call an email API
    # For learning, we just simulate it
    print(f"\n[SEND EMAIL TOOL] Actually sending email now...")
    print(f"  To      : {to}")
    print(f"  Subject : {subject}")
    print(f"  Body    : {body}")

    return {
        "status": "sent",
        "message": f"Email successfully sent to {to}",
    }