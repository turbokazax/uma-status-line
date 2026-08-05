import collections
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from uma_statusline import pixel_sprite, sprite_art, theme


def solid(width, height, colour, alpha=255):
    return bytes(bytearray(colour + (alpha,)) * (width * height))


class ArtTest(unittest.TestCase):
    def test_art_is_present_and_dimensioned_for_both_encodings(self):
        self.assertTrue(pixel_sprite.available())
        self.assertEqual(sprite_art.WIDTH % 2, 0, "width must pack into cells")
        self.assertEqual(sprite_art.HEIGHT % 4, 0, "height must pack into cells")

    def test_sequence_indexes_real_images(self):
        for i in sprite_art.SEQUENCE:
            self.assertIn(i, range(len(sprite_art.IMAGES)))

    def test_every_image_is_the_declared_size(self):
        expect = sprite_art.WIDTH * sprite_art.HEIGHT * 4
        for img in sprite_art.IMAGES:
            self.assertEqual(len(img), expect)

    def test_duplicate_gif_frames_are_stored_once(self):
        self.assertLess(len(sprite_art.IMAGES), len(sprite_art.SEQUENCE))

    def test_frame_wraps_around(self):
        n = len(sprite_art.SEQUENCE)
        self.assertEqual(sprite_art.frame(0), sprite_art.frame(n))
        self.assertEqual(sprite_art.frame(1), sprite_art.frame(n + 1))


class FramingTest(unittest.TestCase):
    """Import must preserve the artist's framing. Trimming transparent margin
    re-centres the character, which visibly shifts the ears and torso relative
    to everything else on the row."""

    SOURCE = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "assets", "kitasan-black", "frames")

    def test_baked_frames_are_byte_identical_to_the_source_pngs(self):
        import glob
        sys.path.insert(0, os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
        from png import read_png_rgba
        files = sorted(glob.glob(os.path.join(self.SOURCE, "*.png")))
        if not files:
            self.skipTest("source art not present")
        self.assertEqual(len(files), len(sprite_art.SEQUENCE))
        for i, path in enumerate(files):
            w, h, rgba = read_png_rgba(path)
            self.assertEqual((w, h), (sprite_art.WIDTH, sprite_art.HEIGHT), path)
            self.assertEqual(rgba, sprite_art.frame(i), path)

    def test_transparent_margin_columns_are_kept(self):
        """The left margin is empty in every frame; it must still be there."""
        blank = 0
        for x in range(sprite_art.WIDTH):
            if any(sprite_art.frame(i)[(y * sprite_art.WIDTH + x) * 4 + 3] >= 128
                   for i in range(len(sprite_art.SEQUENCE))
                   for y in range(sprite_art.HEIGHT)):
                break
            blank += 1
        self.assertGreater(blank, 0, "margin was trimmed away")


class SizeTest(unittest.TestCase):
    def test_braille_packs_2x4_pixels_per_cell(self):
        cells, rows = pixel_sprite.braille_size()
        self.assertEqual(cells, sprite_art.WIDTH // 2)
        self.assertEqual(rows, sprite_art.HEIGHT // 4)

    def test_halfblock_packs_1x2_pixels_per_cell(self):
        cells, rows = pixel_sprite.halfblock_size()
        self.assertEqual(cells, sprite_art.WIDTH)
        self.assertEqual(rows, sprite_art.HEIGHT // 2)

    def test_halfblock_trades_resolution_for_colour(self):
        """Half-block is twice as wide and twice as tall in cells - that cost
        is what buys per-pixel colour."""
        b_cells, b_rows = pixel_sprite.braille_size()
        h_cells, h_rows = pixel_sprite.halfblock_size()
        self.assertEqual(h_cells, b_cells * 2)
        self.assertEqual(h_rows, b_rows * 2)


class CellColourTest(unittest.TestCase):
    DARK = (10, 10, 10)
    SKIN = (255, 237, 211)

    def test_empty_cell_has_no_colour(self):
        self.assertIsNone(pixel_sprite.pick_cell_color(collections.Counter()))

    def test_outline_never_wins_over_a_visible_colour(self):
        votes = collections.Counter({self.DARK: 7, self.SKIN: 1})
        self.assertEqual(pixel_sprite.pick_cell_color(votes), self.SKIN)

    def test_outline_only_cell_keeps_the_outline(self):
        votes = collections.Counter({self.DARK: 8})
        self.assertEqual(pixel_sprite.pick_cell_color(votes), self.DARK)

    def test_most_common_visible_colour_wins(self):
        red, blue = (200, 40, 40), (40, 40, 200)
        votes = collections.Counter({red: 5, blue: 2, self.DARK: 1})
        self.assertEqual(pixel_sprite.pick_cell_color(votes), red)


class RenderTest(unittest.TestCase):
    W, H = 4, 4

    def test_braille_one_line_per_four_pixel_rows(self):
        lines = pixel_sprite.render_braille(
            solid(self.W, self.H, (200, 40, 40)), self.W, self.H, False, False)
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0], "⣿⣿")

    def test_halfblock_one_line_per_two_pixel_rows(self):
        lines = pixel_sprite.render_halfblock(
            solid(self.W, self.H, (200, 40, 40)), self.W, self.H, False, False)
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0], "█" * self.W)

    def test_transparent_pixels_render_blank_but_not_as_whitespace(self):
        """Claude Code trims leading whitespace per status row. A transparent
        pixel written as ' ' vanishes and the row shifts left by however many
        transparent pixels preceded it, tearing the sprite apart."""
        lines = pixel_sprite.render_halfblock(
            solid(self.W, self.H, (0, 0, 0), alpha=0), self.W, self.H,
            False, False)
        self.assertEqual(lines[0], pixel_sprite.BLANK * self.W)
        self.assertNotIn(" ", lines[0])
        self.assertEqual(lines[0].strip(), lines[0], "would be trimmed away")

    def test_halfblock_gives_each_pixel_its_own_colour(self):
        """Top pixel red, bottom pixel blue, in the same cell."""
        rgba = bytearray()
        for y in range(2):
            for _ in range(1):
                rgba += bytes((200, 40, 40, 255) if y == 0 else (40, 40, 200, 255))
        line = pixel_sprite.render_halfblock(bytes(rgba), 1, 2, True, True)[0]
        self.assertIn("38;2;200;40;40", line)   # foreground = top pixel
        self.assertIn("48;2;40;40;200", line)   # background = bottom pixel

    def test_monochrome_emits_no_escapes_in_either_mode(self):
        rgba = solid(self.W, self.H, (200, 40, 40))
        for fn in (pixel_sprite.render_braille, pixel_sprite.render_halfblock):
            for line in fn(rgba, self.W, self.H, False, False):
                self.assertNotIn("\033", line)

    def test_256_fallback_when_truecolor_is_off(self):
        line = pixel_sprite.render_halfblock(
            solid(1, 2, (200, 40, 40)), 1, 2, True, False)[0]
        self.assertIn("38;5;", line)
        self.assertNotIn("38;2;", line)


class AnimationTest(unittest.TestCase):
    def test_only_working_animates(self):
        for state in ("idle", "waiting", "error", "unknown"):
            for t in (0, 3.0, 11.0):
                self.assertEqual(pixel_sprite.frame_index(state, t), 0, state)

    def test_working_advances_with_wall_clock_and_wraps(self):
        n = len(sprite_art.SEQUENCE)
        d = theme.FRAME_DURATION
        for i in range(n * 2):
            self.assertEqual(pixel_sprite.frame_index("working", i * d), i % n)

    def test_mascot_lines_row_count_matches_the_mode(self):
        for mode in ("braille", "halfblock"):
            expected = pixel_sprite.cells_and_rows(mode)[1]
            lines = pixel_sprite.mascot_lines("idle", 0, color=False, mode=mode)
            self.assertEqual(len(lines), expected, mode)

    def test_width_is_stable_across_every_frame(self):
        for mode in ("braille", "halfblock"):
            widths = set()
            for i in range(len(sprite_art.SEQUENCE)):
                lines = pixel_sprite.mascot_lines(
                    "working", i * theme.FRAME_DURATION, color=False, mode=mode)
                widths.update(len(line) for line in lines)
            self.assertEqual(len(widths), 1, mode)


class WhitespaceSurvivalTest(unittest.TestCase):
    """Every row must survive a per-row lstrip() unchanged. If it doesn't, rows
    with more transparent pixels on the left shift further left than their
    neighbours and body parts stop lining up."""

    def test_no_row_starts_with_whitespace_in_any_mode_or_frame(self):
        for mode in ("braille", "halfblock"):
            for i in range(len(sprite_art.SEQUENCE)):
                now = i * theme.FRAME_DURATION
                for color in (False, True):
                    for row in pixel_sprite.mascot_lines(
                            "working", now, color=color, mode=mode):
                        self.assertEqual(row.lstrip(), row,
                                         "%s frame %d colour=%s" % (mode, i, color))

    def test_full_status_rows_survive_trimming(self):
        from uma_statusline import statusline
        for mode in ("braille", "halfblock"):
            rows = statusline.render_tall_rows("working", 0, 200, False, mode)
            self.assertEqual(len({len(r) for r in rows}), 1, mode)
            for row in rows:
                self.assertEqual(row.lstrip(), row, mode)

    def test_indent_is_preserved_through_trimming(self):
        from uma_statusline import layout, statusline
        rows = statusline.render_tall_rows("idle", 0, 200, False, "halfblock")
        indent = layout.row2_indent(200)
        for row in rows:
            self.assertTrue(row.startswith(pixel_sprite.BLANK * indent))


class ColourConversionTest(unittest.TestCase):
    def test_greys_use_the_grey_ramp_not_the_colour_cube(self):
        self.assertIn(theme.rgb_to_256((128, 128, 128)), range(232, 256))

    def test_pure_black_and_white_clamp(self):
        self.assertEqual(theme.rgb_to_256((0, 0, 0)), 16)
        self.assertEqual(theme.rgb_to_256((255, 255, 255)), 231)

    def test_every_colour_maps_into_the_256_range(self):
        for r in range(0, 256, 51):
            for g in range(0, 256, 51):
                for b in range(0, 256, 51):
                    self.assertIn(theme.rgb_to_256((r, g, b)), range(16, 256))

    def test_truecolor_detection_reads_colorterm(self):
        self.assertTrue(theme.truecolor_enabled({"COLORTERM": "truecolor"}))
        self.assertTrue(theme.truecolor_enabled({"COLORTERM": "24bit"}))
        self.assertFalse(theme.truecolor_enabled({}))
        self.assertFalse(theme.truecolor_enabled(
            {"COLORTERM": "truecolor", "UMA_STATUS_NO_TRUECOLOR": "1"}))


if __name__ == "__main__":
    unittest.main()
