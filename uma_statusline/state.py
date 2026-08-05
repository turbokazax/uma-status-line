"""Per-session working/idle state, shared between hook and renderer.

Session ids are hashed before use as filenames, so hostile ids cannot
escape the state directory."""

import hashlib
import json
import os
import tempfile
import time

VALID_STATES = {"idle", "working", "waiting", "error", "unknown"}
# Kept in sync by hand with scripts/uninstall.py's DEFAULT_STATE_DIR: that
# script must not import this package, since it may run after the package
# directory has already been deleted.
DEFAULT_STATE_DIR = os.path.join(
    os.path.expanduser("~"), ".cache", "claude-code", "uma-status"
)


def state_dir():
    return os.environ.get("UMA_STATE_DIR") or DEFAULT_STATE_DIR


def _path(session_id):
    digest = hashlib.sha1(str(session_id).encode("utf-8", "replace")).hexdigest()
    return os.path.join(state_dir(), digest[:16] + ".json")


def read_state(session_id):
    """Return (state, updated_at). Tolerates every kind of broken file."""
    if not session_id:
        return "unknown", None
    try:
        with open(_path(session_id), encoding="utf-8") as fh:
            data = json.load(fh)
        state = data.get("state")
        if state in VALID_STATES:
            updated = data.get("updated_at")
            return state, updated if isinstance(updated, (int, float)) else None
    except Exception:
        pass
    return "unknown", None


def write_state(session_id, state, source_event=""):
    if not session_id or state not in VALID_STATES:
        return
    directory = state_dir()
    try:
        os.makedirs(directory, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(
                    {"state": state, "updated_at": time.time(),
                     "source_event": source_event},
                    fh,
                )
                fh.flush()
            os.replace(tmp, _path(session_id))
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
    except Exception:
        pass  # state is decorative; never propagate


def clear_state(session_id):
    if not session_id:
        return
    try:
        os.unlink(_path(session_id))
    except OSError:
        pass
