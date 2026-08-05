import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from uma_statusline import (braille, layout, pixel_sprite, statusline,
                            tall_frames, theme)


class ArtTest(unittest.TestCase):
    def test_every_matrix_is_the_declared_size(self):
        for name, matrix in tall_frames._ART.items():
            self.assertEqual(len(matrix), tall_frames.DOT_HEIGHT, name)
            for i, dot_row in enumerate(matrix):
                self.assertEqual(len(dot_row), tall_frames.DOT_WIDTH,
                                 "%s row %d" % (name, i))
                self.assertEqual(set(dot_row) - {"#", "."}, set(),
                                 "%s row %d" % (name, i))

    def test_idle_and_all_run_frames_exist(self):
        self.assertIn("idle", tall_frames._ART)
        self.assertEqual(len(tall_frames.RUN_LINES), 7)
        for name in tall_frames.RUN_ORDER:
            self.assertIn(name, tall_frames._ART)

    def test_every_frame_has_stable_row_count_and_width(self):
        for lines in [tall_frames.IDLE_LINES] + tall_frames.RUN_LINES:
            self.assertEqual(len(lines), tall_frames.SPRITE_ROWS)
            for line in lines:
                self.assertEqual(len(line), tall_frames.SPRITE_CELLS)

    def test_run_frames_are_distinct_from_each_other_and_from_idle(self):
        seen = ["".join(tall_frames.IDLE_LINES)]
        for lines in tall_frames.RUN_LINES:
            joined = "".join(lines)
            self.assertNotIn(joined, seen)
            seen.append(joined)

    def test_run_frames_share_the_head_so_it_reads_as_one_character(self):
        heads = {"".join(m[:7]) for name, m in tall_frames._ART.items()
                 if name in tall_frames.RUN_ORDER}
        self.assertEqual(len(heads), 1)


class BrailleLinesTest(unittest.TestCase):
    def test_splits_into_one_line_per_four_dot_rows(self):
        matrix = ["##"] * 12
        self.assertEqual(len(braille.matrix_to_braille_lines(matrix)), 3)

    def test_partial_final_chunk_is_padded_not_dropped(self):
        lines = braille.matrix_to_braille_lines(["##"] * 6)
        self.assertEqual(len(lines), 2)
        self.assertEqual(len(lines[1]), 1)

    def test_empty_matrix(self):
        self.assertEqual(braille.matrix_to_braille_lines([]), [])


class FrameSelectionTest(unittest.TestCase):
    def test_non_working_states_all_use_the_idle_frame(self):
        for state in ("idle", "waiting", "error", "unknown"):
            self.assertEqual(tall_frames.frame_lines(state, 12.0),
                             tall_frames.IDLE_LINES)

    def test_working_cycles_by_wall_clock(self):
        d = theme.FRAME_DURATION
        for i in range(len(tall_frames.RUN_LINES) * 2):
            expected = tall_frames.RUN_LINES[i % len(tall_frames.RUN_LINES)]
            self.assertEqual(tall_frames.frame_lines("working", i * d), expected)

    def test_mascot_rows_are_styled_segments(self):
        rows = tall_frames.mascot_rows("idle", 0)
        self.assertEqual(len(rows), tall_frames.SPRITE_ROWS)
        for segments in rows:
            self.assertEqual(len(segments), 1)
            style, text = segments[0]
            self.assertIn(style, theme.PALETTE_256)
            self.assertEqual(len(text), tall_frames.SPRITE_CELLS)


class TallRenderTest(unittest.TestCase):
    """Row-two rendering. Every case pins the pixel mode explicitly: the row
    count and colour encoding both depend on it, so an unpinned test would
    silently follow whatever the installed default happens to be."""

    MODES = ("braille", "halfblock")

    def _rows(self, state, columns, color, mode):
        return statusline.render_tall_rows(state, 0, columns, color, mode)

    def test_use_tall_requires_config_width_and_braille(self):
        for mode in self.MODES:
            wide = max(theme.TALL_MIN_COLUMNS, statusline.tall_width(mode))
            self.assertTrue(statusline.use_tall(wide, "braille", "tall", mode))
            self.assertFalse(statusline.use_tall(wide, "braille", "short", mode))
            self.assertFalse(statusline.use_tall(wide, "block", "tall", mode))
            self.assertFalse(statusline.use_tall(wide - 1, "braille", "tall", mode))

    def test_row_count_matches_the_declared_size_for_each_mode(self):
        for mode in self.MODES:
            expected = (pixel_sprite.cells_and_rows(mode)[1]
                        if pixel_sprite.available() else tall_frames.SPRITE_ROWS)
            rows = self._rows("idle", 200, False, mode)
            self.assertEqual(len(rows), expected, mode)

    def test_rows_never_exceed_the_width(self):
        for mode in self.MODES:
            need = max(theme.TALL_MIN_COLUMNS, statusline.tall_width(mode))
            for columns in (need, need + 5, 80, 100, 120, 160):
                rows = self._rows("working", columns, False, mode)
                for row in rows:
                    self.assertLessEqual(layout.visible_len([("", row)]), columns,
                                         "%s columns=%d" % (mode, columns))

    def test_every_row_has_the_same_visible_width(self):
        """The alignment guarantee. Leading-space counts vary legitimately -
        a transparent pixel renders as a space - so width is the invariant,
        not indentation."""
        for mode in self.MODES:
            rows = self._rows("working", 200, False, mode)
            widths = {layout.visible_len([("", r)]) for r in rows}
            self.assertEqual(len(widths), 1, mode)
            if pixel_sprite.available():
                self.assertEqual(widths.pop() - statusline.tall_width(mode),
                                 layout.row2_indent(200), mode)

    def test_colour_never_leaks_past_the_end_of_a_row(self):
        """A row may legitimately end on an uncoloured glyph, so 'ends with
        reset' is wrong. What must hold is that no colour is still open."""
        for mode in self.MODES:
            for row in self._rows("working", 200, True, mode):
                last_open = max(row.rfind("\033[38"), row.rfind("\033[48"))
                if last_open == -1:
                    continue
                self.assertLess(last_open, row.rfind("\033[0m"), mode)

    def test_monochrome_has_no_escapes(self):
        for mode in self.MODES:
            for row in self._rows("working", 200, False, mode):
                self.assertNotIn("\033", row, mode)

    def test_narrow_pane_falls_back_to_the_one_row_mascot(self):
        ctx = {"session_id": None, "model_name": "Opus",
               "current_dir": os.getcwd(), "context_used_percent": 10.0}
        original_h, original_m = theme.MASCOT_HEIGHT, theme.PIXEL_MODE
        theme.MASCOT_HEIGHT = "tall"
        try:
            for mode in self.MODES:
                theme.PIXEL_MODE = mode
                need = max(theme.TALL_MIN_COLUMNS, statusline.tall_width(mode))
                self.assertEqual(
                    len(statusline.render(ctx, need - 1, now=0, color=False)), 2,
                    mode)
                expected = (pixel_sprite.cells_and_rows(mode)[1]
                            if pixel_sprite.available() else tall_frames.SPRITE_ROWS)
                self.assertEqual(
                    len(statusline.render(ctx, 200, now=0, color=False)),
                    1 + expected, mode)
        finally:
            theme.MASCOT_HEIGHT, theme.PIXEL_MODE = original_h, original_m


class TallFlagTest(unittest.TestCase):
    """--tall on the command is how the installer selects the tall sprite; a
    settings `env` entry would leak into every command Claude Code runs."""

    SCRIPT = os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "uma_statusline", "statusline.py")
    SAMPLE = ('{"session_id":"t","model":{"display_name":"Opus"},'
              '"workspace":{"current_dir":"/tmp"}}')

    def _run(self, *argv):
        import subprocess
        env = dict(os.environ, COLUMNS="200", NO_COLOR="1",
                   UMA_STATUS_HEIGHT="short")
        return subprocess.run([sys.executable, self.SCRIPT] + list(argv),
                              input=self.SAMPLE, capture_output=True,
                              text=True, env=env, timeout=10)

    def test_flag_selects_tall_and_no_flag_stays_two_rows(self):
        for flag, mode in (("--braille", "braille"), ("--halfblock", "halfblock")):
            tall = self._run("--tall", flag)
            self.assertEqual(tall.returncode, 0, flag)
            self.assertEqual(tall.stderr, "", flag)
            expected = (pixel_sprite.cells_and_rows(mode)[1]
                        if pixel_sprite.available() else tall_frames.SPRITE_ROWS)
            self.assertEqual(len(tall.stdout.rstrip("\n").split("\n")),
                             1 + expected, flag)
        short = self._run()
        self.assertEqual(len(short.stdout.rstrip("\n").split("\n")), 2)


if __name__ == "__main__":
    unittest.main()
