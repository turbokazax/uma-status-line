import re
import unittest

from uma_statusline import block_sprite, theme

ANSI = re.compile(r"\033\[[0-9;]*m")


def _plain(painted):
    return ANSI.sub("", painted)


class BlockSpriteTest(unittest.TestCase):
    def test_four_distinct_run_frames(self):
        painted = [block_sprite.render_sprite("working", i, color=False)[1]
                   for i in range(4)]
        self.assertEqual(len(set(painted)), 4)

    def test_idle_differs_from_running(self):
        idle = block_sprite.render_sprite("idle", 0, color=False)[1]
        running = {block_sprite.render_sprite("working", i, color=False)[1]
                  for i in range(4)}
        self.assertNotIn(idle, running)

    def test_sprite_width_stable_across_all_states(self):
        widths = set()
        for i in range(4):
            _, painted = block_sprite.render_sprite("working", i, color=False)
            widths.add(len(_plain(painted)))
        _, idle_painted = block_sprite.render_sprite("idle", 0, color=False)
        widths.add(len(_plain(idle_painted)))
        self.assertEqual(len(widths), 1)

    def test_monochrome_has_no_escapes(self):
        _, painted = block_sprite.render_sprite("working", 0, color=False)
        self.assertNotIn("\033", painted)

    def test_color_resets_balanced(self):
        _, painted = block_sprite.render_sprite("working", 0, color=True)
        codes = ANSI.findall(painted)
        opens = [c for c in codes if c != "\033[0m"]
        resets = [c for c in codes if c == "\033[0m"]
        self.assertEqual(len(opens), len(resets))

    def test_monochrome_shape_still_conveys_silhouette(self):
        # off cells are literal spaces, on cells are glyphs - legible without color
        _, painted = block_sprite.render_sprite("idle", 0, color=False)
        self.assertTrue(any(ch in painted for ch in "▀▄█"))
        self.assertIn(" ", painted)

    def test_fits_budget_by_trimming(self):
        for budget in (0, 1, 3, 6, 8, 20):
            length, painted = block_sprite.render("working", 0, budget, color=False)
            self.assertLessEqual(length, budget if budget else 0)
            self.assertLessEqual(len(_plain(painted)), budget)

    def test_compact_drops_motion_and_label(self):
        length, painted = block_sprite.render(
            "working", 0, 100, color=False, compact=True)
        self.assertNotIn("DASH", painted)
        self.assertEqual(length, block_sprite.SPRITE_CELLS)

    def test_frame_selection_by_time(self):
        d = theme.FRAME_DURATION
        for i in range(8):
            self.assertEqual(block_sprite.frame_index(i * d), i % 4)


if __name__ == "__main__":
    unittest.main()
