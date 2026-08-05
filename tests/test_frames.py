import unittest

from uma_statusline import frames, theme


def _text(segments):
    return "".join(t for _, t in segments)


class FramesTest(unittest.TestCase):
    def test_four_distinct_run_frames(self):
        self.assertEqual(len(frames.RUN_SPRITES), 4)
        self.assertEqual(len(set(frames.RUN_SPRITES)), 4)

    def test_idle_differs_from_running(self):
        self.assertNotIn(frames.IDLE_SPRITE, frames.RUN_SPRITES)

    def test_sprites_width_stable(self):
        widths = {len(s) for s in frames.RUN_SPRITES}
        widths.add(len(frames.IDLE_SPRITE))
        self.assertEqual(widths, {frames.SPRITE_CELLS})

    def test_full_working_rows_width_stable(self):
        widths = set()
        for i in range(4):
            segs = frames.mascot_segments("working", i * theme.FRAME_DURATION)
            widths.add(len(_text(segs)))
        self.assertEqual(len(widths), 1)

    def test_frame_selection_by_time(self):
        d = theme.FRAME_DURATION
        for i in range(8):
            self.assertEqual(frames.frame_index(i * d), i % 4)

    def test_compact_has_no_motion_or_label(self):
        segs = frames.mascot_segments("working", 0, compact=True)
        self.assertEqual(len(segs), 1)
        self.assertEqual(segs[0][0], "character")

    def test_unknown_state_falls_back(self):
        segs = frames.mascot_segments("mystery", 0)
        self.assertIn(frames.IDLE_SPRITE, _text(segs))


if __name__ == "__main__":
    unittest.main()
