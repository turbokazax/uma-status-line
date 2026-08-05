import subprocess
import unittest
from unittest import mock

from uma_statusline import git_info


def _proc(rc, out):
    return subprocess.CompletedProcess([], rc, stdout=out, stderr="")


class GitInfoTest(unittest.TestCase):
    def test_normal_branch(self):
        with mock.patch.object(git_info.subprocess, "run",
                               return_value=_proc(0, "main\n")):
            self.assertEqual(git_info.git_branch("/tmp"), "main")

    def test_unicode_branch(self):
        with mock.patch.object(git_info.subprocess, "run",
                               return_value=_proc(0, "функция/скачки\n")):
            self.assertEqual(git_info.git_branch("/tmp"), "функция/скачки")

    def test_detached_head(self):
        results = [_proc(1, ""), _proc(0, "a1b2c3d\n")]
        with mock.patch.object(git_info.subprocess, "run",
                               side_effect=results):
            self.assertEqual(git_info.git_branch("/tmp"), "detached@a1b2c3d")

    def test_non_repo(self):
        with mock.patch.object(git_info.subprocess, "run",
                               return_value=_proc(128, "")):
            self.assertIsNone(git_info.git_branch("/tmp"))

    def test_timeout(self):
        with mock.patch.object(
            git_info.subprocess, "run",
            side_effect=subprocess.TimeoutExpired("git", 0.5),
        ):
            self.assertIsNone(git_info.git_branch("/tmp"))

    def test_missing_git(self):
        with mock.patch.object(git_info.subprocess, "run",
                               side_effect=FileNotFoundError):
            self.assertIsNone(git_info.git_branch("/tmp"))

    def test_deleted_directory(self):
        self.assertIsNone(git_info.git_branch("/definitely/not/here-xyz"))

    def test_bad_cwd_values(self):
        for cwd in (None, "", 42, []):
            self.assertIsNone(git_info.git_branch(cwd))


if __name__ == "__main__":
    unittest.main()
