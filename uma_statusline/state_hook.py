#!/usr/bin/env python3
"""Claude Code lifecycle hook: map events to per-session mascot state.

Reads the hook event JSON from stdin, writes/clears the session state
file, prints NOTHING to stdout, always exits 0. Debug output goes to
stderr only when UMA_STATUS_DEBUG is set.
"""

import json
import os
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from uma_statusline import state
else:
    from . import state

EVENT_STATE = {
    "SessionStart": "idle",
    "UserPromptSubmit": "working",
    "PreToolUse": "working",
    "PostToolUse": "working",
    "Stop": "idle",
    "StopFailure": "error",
    "PermissionRequest": "waiting",
}

NOTIFICATION_STATE = {
    "permission_prompt": "waiting",
    "idle_prompt": "idle",
}


def handle_event(data):
    if not isinstance(data, dict):
        return
    session_id = data.get("session_id")
    if not isinstance(session_id, str) or not session_id:
        return
    event = data.get("hook_event_name")

    if event == "SessionEnd":
        state.clear_state(session_id)
        return
    if event == "Notification":
        new_state = NOTIFICATION_STATE.get(data.get("notification_type"))
    else:
        new_state = EVENT_STATE.get(event)
    if new_state:
        state.write_state(session_id, new_state, source_event=str(event))


def main():
    try:
        try:
            data = json.load(sys.stdin)
        except Exception:
            data = None
        handle_event(data)
    except Exception as exc:
        if os.environ.get("UMA_STATUS_DEBUG"):
            print("uma state_hook error: %r" % exc, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
