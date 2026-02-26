# ADK Tool Confirmation — Learning Project

---

## What This Project Teaches

Sometimes your agent should NOT just go ahead and do things without checking with you first. Examples:

- "Send this email" → **Are you sure?**
- "Delete this file" → **Are you sure? Also, want a backup?**
- "Transfer $500" → **Are you sure? Confirm the amount.**

ADK has a built-in **Tool Confirmation** system for exactly this. The agent pauses, asks you, waits for your response, then resumes.

This project demos both types:

| Type | Tool | How |
|------|------|-----|
| Boolean | `send_email` | `FunctionTool(fn, require_confirmation=True)` |
| Advanced | `delete_file` | `tool_context.request_confirmation(hint, payload)` |

---

## Setup

```bash
uv sync
# add OPENAI_API_KEY to .env
uv run python main.py
```

---

## What You'll See

### Demo 1 — Boolean (send_email)

```
[YOU] Send an email to raju@example.com ...

=======================================================
⚠  CONFIRMATION REQUIRED
=======================================================
The agent wants to run a tool. Do you approve?
  Type 'yes' to approve, anything else to decline: yes
=======================================================

[SEND EMAIL TOOL] Actually sending email now...
  To      : raju@example.com
  Subject : Hello
  Body    : Testing tool confirmation

[AGENT] The email has been sent to raju@example.com.
```

Type `no` instead and the tool never runs — the agent is told it was declined.

---

### Demo 2 — Advanced (delete_file)

```
[YOU] Delete the file named 'old_report.csv'

=======================================================
⚠  CONFIRMATION REQUIRED
=======================================================
Hint    : The agent wants to delete 'old_report.csv'. Please confirm...
Payload : {
  "confirmed": false,
  "create_backup": false
}

Fill in the payload fields:
  confirmed (true/false) [False]: true
  create_backup (true/false) [False]: true
=======================================================

[DELETE FILE TOOL] Confirmation received!
  confirmed     : True
  create_backup : True
[DELETE FILE TOOL] Creating backup of 'old_report.csv'...
[DELETE FILE TOOL] Deleting 'old_report.csv'...

[AGENT] The file 'old_report.csv' has been deleted. A backup was created first.
```

---

## How Each Type Works

### Boolean Confirmation

**You do this in `agent.py`:**
```python
FunctionTool(send_email, require_confirmation=True)
```

That's literally the entire change. ADK handles the pause and the yes/no question automatically. The tool function itself (`send_email`) is completely unaware of the confirmation — it's pure business logic.

```
Agent decides to call send_email
        │
        ▼
ADK sees require_confirmation=True
        │
        ▼
ADK pauses → emits adk_request_confirmation event
        │
        ▼
Your client handles it → user types yes/no → sends FunctionResponse back
        │
     yes │                  no │
        ▼                      ▼
send_email() runs         tool is skipped
```

---

### Advanced Confirmation

**You do this inside the tool function itself (`delete_file.py`):**

```python
def delete_file(filename: str, tool_context: ToolContext) -> dict:

    tool_confirmation = tool_context.tool_confirmation

    if not tool_confirmation:
        # First call — no response yet, ask for it
        tool_context.request_confirmation(
            hint="Do you want to delete this file?",
            payload={"confirmed": False, "create_backup": False},
        )
        return {"status": "waiting"}   # ← paused here

    # Second call — response arrived, read it
    if tool_confirmation.payload["confirmed"]:
        # proceed with deletion
        ...
```

The tool is called **twice**:
- **Call 1**: `tool_confirmation` is `None` → calls `request_confirmation()` → returns "waiting"
- **Call 2**: `tool_confirmation` has the user's payload → reads `confirmed` and `create_backup` → proceeds

```
Agent calls delete_file (Call 1)
        │
        ▼
tool_confirmation is None
        │
        ▼
tool_context.request_confirmation(hint, payload)
        │
        ▼
ADK pauses → sends hint+payload structure to client
        │
        ▼
User fills in the payload → sends FunctionResponse back
        │
        ▼
Agent calls delete_file AGAIN (Call 2)
        │
        ▼
tool_confirmation.payload is populated
        │
        ▼
Tool reads confirmed + create_backup → executes
```

---

## How the Client Detects a Confirmation Request

In `main.py`, we watch every event for this:

```python
for part in event.content.parts:
    if part.function_call and part.function_call.name == "adk_request_confirmation":
        # ADK is pausing — handle the confirmation
```

When we find it, we:
1. Read the `hint` and `payload` from `function_call.args`
2. Ask the user to fill in values
3. Send a `FunctionResponse` back with `name="adk_request_confirmation"` and the same `id`
4. Call `runner.run_async()` again with that response — agent resumes

---

## Key Rule — Which Type to Use?

```
Simple yes/no?
  → Boolean: FunctionTool(fn, require_confirmation=True)
  → Zero changes to your tool function

Need extra data from the user? (amounts, preferences, reasons)
  → Advanced: tool_context.request_confirmation(hint, payload)
  → Logic lives inside the tool function
```

---

## Important Limitation (from ADK docs)

> Tool Confirmation does NOT work with `DatabaseSessionService` or `VertexAiSessionService`.
> Use `InMemorySessionService` (which is what we use here).