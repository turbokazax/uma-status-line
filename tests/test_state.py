import json
import os
import tempfile
import unittest

from uma_statusline import state


class StateTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        os.environ["UMA_STATE_DIR"] = self._tmp.name

    def tearDown(self):
        del os.environ["UMA_STATE_DIR"]
        self._tmp.cleanup()

    def test_roundtrip(self):
        state.write_state("sess-1", "working", "UserPromptSubmit")
        value, updated = state.read_state("sess-1")
        self.assertEqual(value, "working")
        self.assertIsInstance(updated, float)

    def test_update(self):
        state.write_state("sess-1", "working")
        state.write_state("sess-1", "idle")
        self.assertEqual(state.read_state("sess-1")[0], "idle")

    def test_missing_file(self):
        self.assertEqual(state.read_state("nope")[0], "unknown")

    def test_empty_and_invalid_json(self):
        state.write_state("sess-1", "working")
        path = state._path("sess-1")
        for content in ("", "{not json", '{"state": "party"}', '{"state": 5}'):
            with open(path, "w") as fh:
                fh.write(content)
            self.assertEqual(state.read_state("sess-1")[0], "unknown")

    def test_invalid_state_not_written(self):
        state.write_state("sess-1", "party")
        self.assertEqual(state.read_state("sess-1")[0], "unknown")

    def test_clear(self):
        state.write_state("sess-1", "working")
        state.clear_state("sess-1")
        self.assertEqual(state.read_state("sess-1")[0], "unknown")
        state.clear_state("sess-1")  # idempotent

    def test_multiple_sessions_independent(self):
        state.write_state("a", "working")
        state.write_state("b", "idle")
        self.assertEqual(state.read_state("a")[0], "working")
        self.assertEqual(state.read_state("b")[0], "idle")

    def test_path_traversal_confined(self):
        evil = "../../../../etc/passwd"
        state.write_state(evil, "working")
        path = state._path(evil)
        self.assertTrue(os.path.realpath(path).startswith(
            os.path.realpath(self._tmp.name)))
        files = os.listdir(self._tmp.name)
        self.assertEqual(len(files), 1)
        self.assertTrue(files[0].endswith(".json"))

    def test_none_session_id(self):
        state.write_state(None, "working")
        self.assertEqual(state.read_state(None)[0], "unknown")

    def test_no_leftover_temp_files(self):
        state.write_state("sess-1", "working")
        leftovers = [f for f in os.listdir(self._tmp.name) if f.endswith(".tmp")]
        self.assertEqual(leftovers, [])

    def test_state_file_is_json(self):
        state.write_state("sess-1", "waiting", "Notification")
        with open(state._path("sess-1")) as fh:
            data = json.load(fh)
        self.assertEqual(data["source_event"], "Notification")


if __name__ == "__main__":
    unittest.main()
