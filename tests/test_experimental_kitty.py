"""Tests for the pure-logic pieces of the experimental Kitty prototype
(frame generation, placement geometry, chunking, stable ids). Cannot test
actual terminal rendering - see CLAUDE.md's manual "Kitty Graphics
Experiment".
"""

import os
import re
import subprocess
import sys
import unittest

EXPERIMENTAL = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "experimental")
sys.path.insert(0, EXPERIMENTAL)

import kitty_sprite  # noqa: E402
import kitty_statusline as ks  # noqa: E402

CHUNK_RE = re.compile(r"\033_G([^;]*);([^\033]*)\033\\")
ALL_FRAMES = ["idle"] + kitty_sprite.FRAME_ORDER


def _encode(frame="idle", cols=None, rows=None, image_id=1, placement_id=2):
    return ks.encode_kitty_transmission(
        kitty_sprite.build_frame(frame),
        image_id=image_id, placement_id=placement_id,
        source_width=ks.SOURCE_WIDTH, source_height=ks.SOURCE_HEIGHT,
        display_cols=cols or ks.DISPLAY_COLS,
        display_rows=rows or ks.DISPLAY_ROWS)


class KittySpriteTest(unittest.TestCase):
    def test_dimensions(self):
        self.assertEqual((kitty_sprite.W, kitty_sprite.H), (96, 64))
        self.assertEqual(kitty_sprite.DISPLAY_COLS, 12)
        self.assertEqual(kitty_sprite.DISPLAY_ROWS, 4)

    def test_every_frame_is_full_rgba(self):
        for name in ALL_FRAMES:
            self.assertEqual(len(kitty_sprite.build_frame(name)), 96 * 64 * 4)

    def test_run_frames_distinct_and_differ_from_idle(self):
        running = [kitty_sprite.build_frame(n) for n in kitty_sprite.FRAME_ORDER]
        self.assertEqual(len(set(running)), 4)
        self.assertNotIn(kitty_sprite.build_frame("idle"), running)

    def test_unknown_frame_raises(self):
        self.assertRaises(ValueError, kitty_sprite.build_frame, "waiting")


class FrameSelectionTest(unittest.TestCase):
    def test_working_cycles_every_run_frame(self):
        picked = [ks.select_frame("working", t) for t in range(8)]
        self.assertEqual(set(picked), set(kitty_sprite.FRAME_ORDER))

    def test_non_working_states_map_to_idle(self):
        for state in ("idle", "waiting", "error", "unknown", None):
            self.assertEqual(ks.select_frame(state, 3.0), "idle")


class StableIdTest(unittest.TestCase):
    def test_stable_across_processes(self):
        code = ("import sys; sys.path.insert(0, %r); import kitty_statusline as k;"
                "print(k.stable_numeric_id('abc', 'uma-image'))" % EXPERIMENTAL)
        out = subprocess.run([sys.executable, "-c", code],
                             capture_output=True, text=True, timeout=30)
        self.assertEqual(out.stdout.strip(),
                         str(ks.stable_numeric_id("abc", "uma-image")))

    def test_namespaces_and_sessions_differ(self):
        self.assertNotEqual(ks.stable_numeric_id("abc", "uma-image"),
                            ks.stable_numeric_id("abc", "uma-placement"))
        ids = {ks.stable_numeric_id("s-%d" % i, "uma-image") for i in range(50)}
        self.assertGreater(len(ids), 45)

    def test_always_positive_and_defined_without_session(self):
        for sid in (None, "", "x"):
            value = ks.stable_numeric_id(sid, "uma-image")
            self.assertGreater(value, 0)
            self.assertLess(value, 2 ** 31)


class EncodingTest(unittest.TestCase):
    def test_source_size_and_placement_in_control_data(self):
        ctrl = CHUNK_RE.findall(_encode())[0][0]
        for expected in ("f=32", "s=96", "v=64", "c=12", "r=4", "i=1", "p=2"):
            self.assertIn(expected, ctrl)
        self.assertNotIn("r=1,", ctrl)

    def test_chunking_marks_continuation(self):
        chunks = CHUNK_RE.findall(_encode())
        self.assertGreater(len(chunks), 1)
        for ctrl, _ in chunks[:-1]:
            self.assertIn("m=1", ctrl)
        self.assertIn("m=0", chunks[-1][0])
        self.assertNotIn("i=1", chunks[1][0])  # control data only on chunk one

    def test_wrong_byte_count_rejected(self):
        self.assertRaises(ValueError, ks.encode_kitty_transmission,
                          b"short", image_id=1, placement_id=2,
                          source_width=96, source_height=64,
                          display_cols=12, display_rows=4)

    def test_delete_targets_only_this_session(self):
        escape = ks.delete_placement(7, 9)
        self.assertIn("a=d", escape)
        self.assertIn("i=7", escape)
        self.assertIn("p=9", escape)


class LayoutTest(unittest.TestCase):
    def test_wide_pane_gets_full_rectangle(self):
        self.assertEqual(ks.display_rect(120), (12, 4))

    def test_narrow_pane_keeps_four_rows(self):
        self.assertEqual(ks.display_rect(10), (10, 4))

    def test_very_narrow_pane_disables_image(self):
        self.assertIsNone(ks.display_rect(6))

    def test_status_rows_reserve_four_mascot_rows(self):
        rows = ks.build_status_rows("info", "<image>")
        self.assertEqual(len(rows), 1 + ks.DISPLAY_ROWS)
        self.assertEqual(rows[0], "info")
        self.assertIn("<image>", rows[1])
        self.assertTrue(all(r.strip() == "" for r in rows[2:]))


class ScriptTest(unittest.TestCase):
    def _run(self, columns="100", **env):
        return subprocess.run(
            [sys.executable, os.path.join(EXPERIMENTAL, "kitty_statusline.py")],
            input='{"model":{"display_name":"Opus"},"session_id":"t1"}',
            capture_output=True, text=True, timeout=30,
            env=dict(os.environ, COLUMNS=columns, **env))

    def test_wide_pane_emits_five_rows_with_image(self):
        out = self._run()
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("\033_G", out.stdout)
        self.assertEqual(len(out.stdout.rstrip("\n").split("\n")), 5)

    def test_narrow_pane_falls_back_to_text_and_deletes_image(self):
        out = self._run(columns="6")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("a=d", out.stdout)  # stale placement cleared
        self.assertNotIn("a=T", out.stdout)
        self.assertEqual(len(out.stdout.rstrip("\n").split("\n")), 2)

    def test_disabled_via_env(self):
        out = self._run(UMA_KITTY="0")
        self.assertNotIn("a=T", out.stdout)

    def test_broken_sprite_keeps_row_one_and_prints_no_traceback(self):
        # Force build_frame to explode via an unusable frame duration source.
        code = (
            "import sys; sys.path.insert(0, %r);\n"
            "import kitty_statusline as k, kitty_sprite;\n"
            "kitty_sprite.build_frame = lambda name: b'broken';\n"
            "sys.stdin = open(%r);\n"
            "k.main()\n" % (EXPERIMENTAL, os.devnull))
        out = subprocess.run([sys.executable, "-c", code], capture_output=True,
                             text=True, timeout=30,
                             env=dict(os.environ, COLUMNS="100"))
        self.assertEqual(out.returncode, 0)
        self.assertNotIn("Traceback", out.stdout)
        self.assertNotIn("Traceback", out.stderr)
        self.assertNotIn("a=T", out.stdout)
        self.assertTrue(out.stdout.strip())  # row one survived


if __name__ == "__main__":
    unittest.main()
