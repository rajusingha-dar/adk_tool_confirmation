# main.py
#
# Interactive runner that handles BOTH confirmation types.
#
# WHAT HAPPENS WHEN YOU RUN:
#
#   DEMO 1 (Boolean — send_email):
#     You ask the agent to send an email.
#     ADK pauses → prints "⚠ CONFIRMATION REQUIRED" → you type yes/no
#     yes → email is sent   |   no → email is skipped
#
#   DEMO 2 (Advanced — delete_file):
#     You ask the agent to delete a file.
#     ADK pauses → prints the hint + payload → you fill in confirmed + create_backup
#     Tool runs again with your response → proceeds or cancels
#
# HOW CONFIRMATION EVENTS ARE DETECTED:
#   ADK signals a paused confirmation by emitting a function_call event
#   whose name is "adk_request_confirmation".
#   We watch for this in the event loop, collect the function_call_id,
#   then send a FunctionResponse back to resume the agent.

import asyncio
import json
from dotenv import load_dotenv
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from agent import agent

load_dotenv()

APP_NAME    = "confirmation-demo"
USER_ID     = "learner"
SESSION_ID_1 = "demo-session-email"   # separate session for Demo 1
SESSION_ID_2 = "demo-session-delete"  # separate session for Demo 2


def find_confirmation_request(event):
    """
    Check if this event is a tool confirmation request from ADK.
    Returns the function_call part if found, else None.
    """
    if not event.content or not event.content.parts:
        return None
    for part in event.content.parts:
        if (
            part.function_call
            and part.function_call.name == "adk_request_confirmation"
        ):
            return part.function_call
    return None


async def run_with_confirmation(runner, session_id: str, user_text: str):
    """
    Send a message, watch for confirmation requests, handle them interactively,
    and resume until a final response is received.
    """
    new_message = types.Content(
        role="user",
        parts=[types.Part(text=user_text)],
    )

    print(f"\n[YOU] {user_text}")

    while True:
        confirmation_call = None

        # ── Run the agent (or resume after confirmation) ──────────────────────
        async for event in runner.run_async(
            user_id=USER_ID,
            session_id=session_id,
            new_message=new_message,
        ):
            # Check if agent printed something (non-final text)
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text and not event.is_final_response():
                        print(f"\n[AGENT thinking] {part.text}")

            # Check for confirmation request
            fc = find_confirmation_request(event)
            if fc:
                confirmation_call = fc
                break  # pause — need user input before we can continue

            # Final response — we're done
            if event.is_final_response() and event.content:
                for part in event.content.parts:
                    if part.text:
                        print(f"\n[AGENT] {part.text}")
                return  # done

        # ── A confirmation was requested — handle it ───────────────────────────
        if not confirmation_call:
            return  # no more events

        call_id   = confirmation_call.id
        call_args = confirmation_call.args or {}

        # The args contain either:
        #   Boolean mode: nothing special, just a simple yes/no needed
        #   Advanced mode: a "hint" string and a "payload" dict

        hint    = call_args.get("hint", "")
        payload = call_args.get("payload", None)

        print("\n" + "=" * 55)
        print("⚠  CONFIRMATION REQUIRED")
        print("=" * 55)

        if payload is not None:
            # ── ADVANCED CONFIRMATION ──────────────────────────────────────────
            print(f"Hint    : {hint}")
            print(f"Payload : {json.dumps(payload, indent=2)}")
            print()
            print("Fill in the payload fields:")

            # Walk through each key and ask the user for a value
            updated_payload = {}
            for key, default in payload.items():
                if isinstance(default, bool):
                    raw = input(f"  {key} (true/false) [{default}]: ").strip().lower()
                    updated_payload[key] = True if raw == "true" else (False if raw == "false" else default)
                else:
                    raw = input(f"  {key} [{default}]: ").strip()
                    updated_payload[key] = raw if raw else default

            response_data = updated_payload

        else:
            # ── BOOLEAN CONFIRMATION ───────────────────────────────────────────
            print("The agent wants to run a tool. Do you approve?")
            raw = input("  Type 'yes' to approve, anything else to decline: ").strip().lower()
            response_data = {"confirmed": raw == "yes"}

        print("=" * 55)

        # ── Build the FunctionResponse to send back to ADK ────────────────────
        new_message = types.Content(
            role="user",
            parts=[
                types.Part(
                    function_response=types.FunctionResponse(
                        id=call_id,
                        name="adk_request_confirmation",  # must be this exact name
                        response=response_data,
                    )
                )
            ],
        )
        # Loop back — runner.run_async will resume from where it paused


async def main():
    session_service = InMemorySessionService()

    # Create a separate session for each demo to avoid context bleed
    await session_service.create_session(
        app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID_1,
    )
    await session_service.create_session(
        app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID_2,
    )

    runner = Runner(
        agent=agent,
        app_name=APP_NAME,
        session_service=session_service,
    )

    print("\n" + "=" * 55)
    print("DEMO 1 — Boolean Confirmation (send_email)")
    print("=" * 55)
    await run_with_confirmation(
        runner, SESSION_ID_1,
        "Send an email to raju@example.com with subject 'Hello' and body 'Testing tool confirmation'",
    )

    print("\n\n" + "=" * 55)
    print("DEMO 2 — Advanced Confirmation (delete_file)")
    print("=" * 55)
    await run_with_confirmation(
        runner, SESSION_ID_2,
        "Delete the file named 'old_report.csv'",
    )


if __name__ == "__main__":
    asyncio.run(main())