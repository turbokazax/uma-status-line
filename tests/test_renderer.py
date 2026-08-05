import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

from uma_statusline import statusline

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO, "uma_statusline", "statusline.py")

SAMPLE = {
    "session_id": "abc123",
    "model": {"id": "claude-opus-5", "display_name": "Opus"},
    "workspace": {"current_dir": "/tmp", "project_dir": "/tmp"},
    "context_window": {"used_percentage": 62.0},
}

ANSI = re.compile(r"\033\[[0-9;]*m")


def run_script(stdin_text, env_extra=None):
    # Pin the height: without this the suite inherits whatever the developer's
    # shell happens to have set and the row-count assertions become flaky.
    env = dict(os.environ, COLUMNS="100", NO_COLOR="1",
               UMA_STATUS_HEIGHT="short")
    env.update(env_extra or {})
    return subprocess.run(
        [sys.executable, SCRIPT], input=stdin_text,
        capture_output=True, text=True, env=env, timeout=10,
    )


class ParseInputTest(unittest.TestCase):
    def test_complete(self):
        ctx = statusline.parse_input(SAMPLE)
        self.assertEqual(ctx["model_name"], "Opus")
        self.assertEqual(ctx["current_dir"], "/tmp")
        self.assertEqual(ctx["context_used_percent"], 62.0)
        self.assertEqual(ctx["session_id"], "abc123")

    def test_missing_and_null_fields(self):
        for data in ({}, {"model": None}, {"model": {"display_name": None}},
                     {"workspace": "nope"}, {"context_window": {}},
                     {"context_window": {"used_percentage": "62"}},
                     None, [], "hi", 42):
            ctx = statusline.parse_input(data)
            self.assertIsNone(ctx["model_name"])
            self.assertIsNone(ctx["context_used_percent"])

    def test_cwd_fallback_field(self):
        ctx = statusline.parse_input({"cwd": "/somewhere"})
        self.assertEqual(ctx["current_dir"], "/somewhere")

    def test_unknown_extra_fields_ignored(self):
        data = dict(SAMPLE, future_field={"x": 1})
        self.assertEqual(statusline.parse_input(data)["model_name"], "Opus")


class RenderTest(unittest.TestCase):
    def setUp(self):
        self._height = statusline.theme.MASCOT_HEIGHT
        statusline.theme.MASCOT_HEIGHT = "short"

    def tearDown(self):
        statusline.theme.MASCOT_HEIGHT = self._height

    def test_two_rows_monochrome(self):
        ctx = statusline.parse_input(SAMPLE)
        rows = statusline.render(ctx, 100, now=0, color=False)
        self.assertEqual(len(rows), 2)
        self.assertNotIn("\033", "".join(rows))
        self.assertIn("Opus", rows[0])

    def test_color_resets(self):
        ctx = statusline.parse_input(SAMPLE)
        rows = statusline.render(ctx, 100, now=0, color=True)
        for row in rows:
            starts = row.count("\033[38;5;")
            resets = row.count("\033[0m")
            self.assertEqual(starts, resets)

    def test_get_columns(self):
        self.assertEqual(statusline.get_columns({"COLUMNS": "123"}), 123)
        self.assertEqual(statusline.get_columns({"COLUMNS": "junk"}), 80)
        self.assertEqual(statusline.get_columns({}), 80)
        self.assertEqual(statusline.get_columns({"COLUMNS": "-5"}), 80)


class EndToEndTest(unittest.TestCase):
    def _assert_two_lines(self, result):
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        lines = result.stdout.split("\n")
        self.assertEqual(len(lines), 3)  # two rows + trailing newline
        self.assertEqual(lines[2], "")

    def test_valid_json(self):
        result = run_script(json.dumps(SAMPLE))
        self._assert_two_lines(result)
        self.assertIn("Opus", result.stdout)
        self.assertIn("62%", result.stdout)

    def test_garbage_input(self):
        self._assert_two_lines(run_script("{{{not json"))

    def test_empty_input(self):
        self._assert_two_lines(run_script(""))

    def test_missing_context_shows_placeholder(self):
        data = dict(SAMPLE)
        del data["context_window"]
        result = run_script(json.dumps(data))
        self.assertIn("--%", result.stdout)

    def test_hook_then_render_integration(self):
        with tempfile.TemporaryDirectory() as tmp:
            hook = os.path.join(REPO, "uma_statusline", "state_hook.py")
            env = dict(os.environ, UMA_STATE_DIR=tmp)
            subprocess.run(
                [sys.executable, hook],
                input=json.dumps({"session_id": "abc123",
                                  "hook_event_name": "UserPromptSubmit"}),
                capture_output=True, text=True, env=env, timeout=10)
            result = run_script(json.dumps(SAMPLE),
                                env_extra={"UMA_STATE_DIR": tmp})
            self.assertIn("DASH", result.stdout)


if __name__ == "__main__":
    unittest.main()
