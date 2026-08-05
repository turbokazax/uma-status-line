import json
import os
import subprocess
import sys
import tempfile
import unittest

from uma_statusline import state
from uma_statusline.state_hook import handle_event

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(REPO, "uma_statusline", "state_hook.py")


def run_hook(stdin_text, tmp):
    env = dict(os.environ, UMA_STATE_DIR=tmp)
    return subprocess.run(
        [sys.executable, HOOK], input=stdin_text,
        capture_output=True, text=True, env=env, timeout=10,
    )


class HookMappingTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        os.environ["UMA_STATE_DIR"] = self._tmp.name

    def tearDown(self):
        del os.environ["UMA_STATE_DIR"]
        self._tmp.cleanup()

    def _event(self, name, **extra):
        return dict({"session_id": "s1", "hook_event_name": name}, **extra)

    def test_event_mapping(self):
        cases = [
            ("SessionStart", "idle"),
            ("UserPromptSubmit", "working"),
            ("PreToolUse", "working"),
            ("PostToolUse", "working"),
            ("Stop", "idle"),
            ("StopFailure", "error"),
            ("PermissionRequest", "waiting"),
        ]
        for event, expected in cases:
            handle_event(self._event(event))
            self.assertEqual(state.read_state("s1")[0], expected, event)

    def test_notification_types(self):
        handle_event(self._event("Notification",
                                 notification_type="permission_prompt"))
        self.assertEqual(state.read_state("s1")[0], "waiting")
        handle_event(self._event("Notification",
                                 notification_type="idle_prompt"))
        self.assertEqual(state.read_state("s1")[0], "idle")
        handle_event(self._event("Notification",
                                 notification_type="auth_success"))
        self.assertEqual(state.read_state("s1")[0], "idle")  # unchanged

    def test_session_end_removes_only_own_file(self):
        handle_event({"session_id": "s1", "hook_event_name": "Stop"})
        handle_event({"session_id": "s2", "hook_event_name": "Stop"})
        handle_event({"session_id": "s1", "hook_event_name": "SessionEnd"})
        self.assertEqual(state.read_state("s1")[0], "unknown")
        self.assertEqual(state.read_state("s2")[0], "idle")

    def test_unknown_event_ignored(self):
        handle_event(self._event("SomeFutureEvent"))
        self.assertEqual(state.read_state("s1")[0], "unknown")

    def test_missing_session_id(self):
        handle_event({"hook_event_name": "Stop"})
        handle_event({"session_id": None, "hook_event_name": "Stop"})
        handle_event({"session_id": 42, "hook_event_name": "Stop"})
        self.assertEqual(os.listdir(self._tmp.name), [])

    def test_non_dict_payload(self):
        for payload in (None, [], "hi", 42):
            handle_event(payload)


class HookSilenceTest(unittest.TestCase):
    def test_valid_event_silent(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_hook(json.dumps(
                {"session_id": "s1", "hook_event_name": "Stop"}), tmp)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertEqual(result.stderr, "")

    def test_invalid_json_silent(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_hook("{{{", tmp)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertEqual(result.stderr, "")

    def test_empty_input_silent(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_hook("", tmp)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
