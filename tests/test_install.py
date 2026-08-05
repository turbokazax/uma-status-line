import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INSTALL = os.path.join(REPO, "scripts", "install.py")
UNINSTALL = os.path.join(REPO, "scripts", "uninstall.py")


def run(script, claude_dir, *extra):
    return subprocess.run(
        [sys.executable, script, "--claude-dir", claude_dir, *extra],
        capture_output=True, text=True, timeout=30)


class InstallTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.claude_dir = self._tmp.name
        self.settings_path = os.path.join(self.claude_dir, "settings.json")

    def tearDown(self):
        self._tmp.cleanup()

    def _settings(self):
        with open(self.settings_path) as fh:
            return json.load(fh)

    def test_fresh_install(self):
        result = run(INSTALL, self.claude_dir)
        self.assertEqual(result.returncode, 0, result.stderr)
        settings = self._settings()
        self.assertIn("statusline-uma", settings["statusLine"]["command"])
        self.assertEqual(settings["statusLine"]["refreshInterval"], 1)
        self.assertIn("UserPromptSubmit", settings["hooks"])
        renderer = os.path.join(self.claude_dir, "statusline-uma",
                                "uma_statusline", "statusline.py")
        self.assertTrue(os.path.isfile(renderer))

    def test_preserves_unrelated_settings_and_hooks(self):
        original = {
            "model": "sonnet",
            "env": {"FOO": "bar"},
            "hooks": {"Stop": [{"hooks": [
                {"type": "command", "command": "my-other-hook.sh"}]}]},
        }
        with open(self.settings_path, "w") as fh:
            json.dump(original, fh)
        run(INSTALL, self.claude_dir)
        settings = self._settings()
        self.assertEqual(settings["model"], "sonnet")
        self.assertEqual(settings["env"], {"FOO": "bar"})
        stop_cmds = [h["command"] for e in settings["hooks"]["Stop"]
                     for h in e["hooks"]]
        self.assertIn("my-other-hook.sh", stop_cmds)
        self.assertTrue(any("statusline-uma" in c for c in stop_cmds))
        backups = [f for f in os.listdir(self.claude_dir)
                   if f.startswith("settings.json.uma-backup")]
        self.assertEqual(len(backups), 1)

    def test_refuses_foreign_statusline_without_force(self):
        with open(self.settings_path, "w") as fh:
            json.dump({"statusLine": {"type": "command",
                                      "command": "other.sh"}}, fh)
        result = run(INSTALL, self.claude_dir)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self._settings()["statusLine"]["command"], "other.sh")
        result = run(INSTALL, self.claude_dir, "--force")
        self.assertEqual(result.returncode, 0)
        self.assertIn("statusline-uma", self._settings()["statusLine"]["command"])

    def test_reinstall_does_not_duplicate_hooks(self):
        run(INSTALL, self.claude_dir)
        run(INSTALL, self.claude_dir)
        settings = self._settings()
        for event, entries in settings["hooks"].items():
            ours = [e for e in entries if any(
                "statusline-uma" in h["command"] for h in e["hooks"])]
            self.assertEqual(len(ours), 1, event)

    def test_uninstall_roundtrip(self):
        original = {
            "model": "sonnet",
            "hooks": {"Stop": [{"hooks": [
                {"type": "command", "command": "my-other-hook.sh"}]}]},
        }
        with open(self.settings_path, "w") as fh:
            json.dump(original, fh)
        run(INSTALL, self.claude_dir)
        result = run(UNINSTALL, self.claude_dir)
        self.assertEqual(result.returncode, 0, result.stderr)
        settings = self._settings()
        self.assertNotIn("statusLine", settings)
        self.assertEqual(settings["model"], "sonnet")
        self.assertEqual(
            settings["hooks"]["Stop"][0]["hooks"][0]["command"],
            "my-other-hook.sh")
        self.assertFalse(os.path.isdir(
            os.path.join(self.claude_dir, "statusline-uma")))
        # backups intact
        self.assertTrue(any(f.startswith("settings.json.uma-backup")
                            for f in os.listdir(self.claude_dir)))

    def test_uninstall_twice_safe(self):
        run(INSTALL, self.claude_dir)
        run(UNINSTALL, self.claude_dir)
        result = run(UNINSTALL, self.claude_dir)
        self.assertEqual(result.returncode, 0)

    def test_installed_renderer_runs(self):
        run(INSTALL, self.claude_dir)
        renderer = os.path.join(self.claude_dir, "statusline-uma",
                                "uma_statusline", "statusline.py")
        env = dict(os.environ, COLUMNS="100", NO_COLOR="1")
        result = subprocess.run(
            [sys.executable, renderer],
            input='{"model":{"display_name":"Opus"}}',
            capture_output=True, text=True, env=env, timeout=10)
        self.assertEqual(result.returncode, 0)
        self.assertIn("Opus", result.stdout)


if __name__ == "__main__":
    unittest.main()
