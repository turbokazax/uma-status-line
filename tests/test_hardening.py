"""Regressions for defects found in the pre-release review. Each test names the
concrete input that used to break, so a reintroduction fails loudly.
"""

import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

import png  # noqa: E402
from uma_statusline import layout, pixel_sprite, statusline, theme  # noqa: E402

SCRIPT = os.path.join(REPO, "uma_statusline", "statusline.py")
CUBE = [0, 95, 135, 175, 215, 255]


def run_renderer(payload, **env_extra):
    env = dict(os.environ, COLUMNS="100", NO_COLOR="1",
               UMA_STATUS_HEIGHT="short", **env_extra)
    return subprocess.run([sys.executable, SCRIPT], input=payload,
                          capture_output=True, text=True, env=env, timeout=10)


def build_png(ctype, idat, plte=None, trns=None, width=2, height=1):
    def chunk(tag, data):
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c))
    out = b"\x89PNG\r\n\x1a\n" + chunk(
        b"IHDR", struct.pack(">IIBBBBB", width, height, 8, ctype, 0, 0, 0))
    if plte is not None:
        out += chunk(b"PLTE", plte)
    if trns is not None:
        out += chunk(b"tRNS", trns)
    return out + chunk(b"IDAT", zlib.compress(idat)) + chunk(b"IEND", b"")


class ContextPercentTest(unittest.TestCase):
    """An arbitrary-precision int passed float() and then raised OverflowError,
    which escaped parse_input and collapsed the status line to a 'Claude' stub."""

    def test_absurdly_large_int_still_renders_a_real_status_line(self):
        result = run_renderer(
            '{"model":{"display_name":"Opus"},"workspace":{"current_dir":"/tmp"},'
            '"context_window":{"used_percentage":%s}}' % ("9" * 400))
        self.assertEqual(result.returncode, 0)
        self.assertIn("Opus", result.stdout)
        self.assertNotEqual(result.stdout.strip(), "Claude")

    def test_hostile_context_values_never_crash_or_write_stderr(self):
        for value in ("true", "false", '"62"', "null", "-5", "1e999", "-1e999",
                      "1e-999", "[]", "{}", "9" * 400, "-" + "9" * 400):
            result = run_renderer('{"context_window":{"used_percentage":%s}}'
                                  % value)
            self.assertEqual(result.returncode, 0, value)
            self.assertEqual(result.stderr, "", value)

    def test_booleans_are_not_silently_treated_as_percentages(self):
        ctx = statusline.parse_input(
            {"context_window": {"used_percentage": True}})
        self.assertIn(ctx["context_used_percent"], (None, 1.0))


class Rgb256Test(unittest.TestCase):
    """The cube mapping picked a non-nearest level for 108 of 256 channel
    values, e.g. dark brown rendering as bright red on non-truecolor terminals."""

    @staticmethod
    def nearest_level(value):
        return min(range(6), key=lambda i: abs(CUBE[i] - value))

    def test_every_channel_value_maps_to_the_nearest_cube_level(self):
        wrong = []
        for v in range(256):
            index = theme.rgb_to_256((v, 0, 0))
            level = (index - 16) // 36
            want = self.nearest_level(v)
            if level != want and abs(CUBE[level] - v) != abs(CUBE[want] - v):
                wrong.append(v)
        self.assertEqual(wrong, [], "non-nearest cube level for %d values"
                         % len(wrong))

    def test_known_regression_colours(self):
        # (108,35,2) used to give 124 (#af0000, bright red) instead of a dark tone
        self.assertEqual(theme.rgb_to_256((108, 35, 2)), 16 + 36 * 1 + 6 * 0 + 0)
        self.assertEqual(theme.rgb_to_256((0, 0, 0)), 16)
        self.assertEqual(theme.rgb_to_256((255, 255, 255)), 231)

    def test_result_is_always_a_valid_256_index(self):
        for r in range(0, 256, 17):
            for g in range(0, 256, 17):
                for b in range(0, 256, 17):
                    self.assertIn(theme.rgb_to_256((r, g, b)), range(16, 256))


class PngDecoderTest(unittest.TestCase):
    """Malformed art must be rejected loudly. A short palette slice silently
    shifted every later pixel, corrupting the image with no error at all."""

    def _write(self, tmp, data):
        path = os.path.join(tmp, "a.png")
        with open(path, "wb") as fh:
            fh.write(data)
        return path

    def test_palette_index_past_the_end_of_plte_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, build_png(
                3, b"\x00\x00\x03", plte=b"\xff\x00\x00"))
            with self.assertRaises(ValueError) as cm:
                png.read_png_rgba(path)
            self.assertIn("PLTE", str(cm.exception))

    def test_indexed_png_without_a_palette_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, build_png(3, b"\x00\x00\x00"))
            with self.assertRaises(ValueError):
                png.read_png_rgba(path)

    def test_colour_key_transparency_is_rejected_not_silently_dropped(self):
        """Accepting it would yield an opaque background - the exact failure
        this pipeline must never produce."""
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, build_png(
                2, b"\x00\xff\x00\x00\x00\x00\x00",
                trns=b"\x00\xff\x00\x00\x00\x00"))
            with self.assertRaises(ValueError) as cm:
                png.read_png_rgba(path)
            self.assertIn("tRNS", str(cm.exception))

    def test_valid_indexed_with_trns_still_decodes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, build_png(
                3, b"\x00\x00\x01", plte=b"\xff\x00\x00\x00\xff\x00",
                trns=b"\x00\xff"))
            w, h, rgba = png.read_png_rgba(path)
            self.assertEqual((w, h), (2, 1))
            self.assertEqual(tuple(rgba), (255, 0, 0, 0, 0, 255, 0, 255))


class SpriteGeometryTest(unittest.TestCase):
    """The renderers index 2x4 / 1x2 blocks unguarded, so art whose dimensions
    don't divide evenly crashed the whole status line."""

    def test_available_rejects_geometry_the_renderers_cannot_pack(self):
        from uma_statusline import sprite_art

        class Fake:
            IMAGES = [b"\x00" * (5 * 4 * 4)]
            WIDTH, HEIGHT = 5, 4          # odd width
            SEQUENCE = [0]
        original = pixel_sprite.sprite_art
        try:
            pixel_sprite.sprite_art = Fake
            self.assertFalse(pixel_sprite.available())
            Fake.WIDTH, Fake.HEIGHT = 4, 3    # height not a multiple of 4
            Fake.IMAGES = [b"\x00" * (4 * 3 * 4)]
            self.assertFalse(pixel_sprite.available())
            Fake.WIDTH, Fake.HEIGHT = 4, 4
            Fake.IMAGES = [b"\x00" * 8]       # truncated image
            self.assertFalse(pixel_sprite.available())
        finally:
            pixel_sprite.sprite_art = original
        self.assertTrue(pixel_sprite.available(), "real art must still load")

    def test_bad_geometry_falls_back_instead_of_breaking_the_status_line(self):
        class Fake:
            IMAGES = [b"\x00" * (5 * 4 * 4)]
            WIDTH, HEIGHT = 5, 4
            SEQUENCE = [0]
        original = pixel_sprite.sprite_art
        height = theme.MASCOT_HEIGHT
        try:
            pixel_sprite.sprite_art = Fake
            theme.MASCOT_HEIGHT = "tall"
            rows = statusline.render(
                {"session_id": None, "model_name": "Opus",
                 "current_dir": "/tmp", "context_used_percent": 10.0},
                200, now=0, color=False)
            self.assertGreaterEqual(len(rows), 2)
        finally:
            pixel_sprite.sprite_art = original
            theme.MASCOT_HEIGHT = height


class IndentTrimmingTest(unittest.TestCase):
    """Claude Code trims leading whitespace per status row, so any indent made
    of spaces silently disappears and the mascot renders flush-left."""

    def test_no_render_path_indents_with_plain_spaces(self):
        heights = {"short": ("braille", "block"), "tall": ("braille",)}
        original_h, original_s = theme.MASCOT_HEIGHT, theme.MASCOT_STYLE
        try:
            for height, styles in heights.items():
                for style in styles:
                    theme.MASCOT_HEIGHT, theme.MASCOT_STYLE = height, style
                    rows = statusline.render(
                        {"session_id": None, "model_name": "Opus",
                         "current_dir": "/tmp", "context_used_percent": 10.0},
                        200, now=0, color=False)
                    for row in rows[1:]:
                        self.assertEqual(row.lstrip(" "), row,
                                         "%s/%s indents with spaces"
                                         % (height, style))
        finally:
            theme.MASCOT_HEIGHT, theme.MASCOT_STYLE = original_h, original_s

    def test_build_row2_indent_survives_a_trim(self):
        row = layout.build_row2([("character", "abc")], 120)
        text = "".join(t for _, t in row)
        self.assertEqual(text.lstrip(" "), text)
        self.assertTrue(text.startswith(theme.BLANK))


class SettingsShapeTest(unittest.TestCase):
    """settings.json belongs to the user and may hold shapes we never wrote.
    Both scripts used to die with a raw AttributeError traceback."""

    HOSTILE = [
        ("statusLine as a bare string", {"statusLine": "my-old-command"}),
        ("hooks as a list", {"hooks": ["oops"]}),
        ("hook entries as strings", {"hooks": {"Stop": ["oops"]}}),
        ("hook entry hooks not a list", {"hooks": {"Stop": [{"hooks": "x"}]}}),
        ("statusLine null", {"statusLine": None}),
    ]

    def _run(self, script, claude_dir):
        return subprocess.run(
            [sys.executable, os.path.join(REPO, "scripts", script),
             "--claude-dir", claude_dir],
            capture_output=True, text=True, timeout=30)

    def test_neither_script_raises_a_traceback(self):
        for label, payload in self.HOSTILE:
            for script in ("install.py", "uninstall.py"):
                with tempfile.TemporaryDirectory() as tmp:
                    path = os.path.join(tmp, "settings.json")
                    with open(path, "w") as fh:
                        json.dump(payload, fh)
                    result = self._run(script, tmp)
                    self.assertNotIn("Traceback", result.stderr,
                                     "%s / %s" % (label, script))

    def test_foreign_statusline_is_never_silently_replaced(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "settings.json")
            with open(path, "w") as fh:
                json.dump({"statusLine": {"type": "command",
                                          "command": "someone-elses"}}, fh)
            result = self._run("install.py", tmp)
            self.assertEqual(result.returncode, 1)
            with open(path) as fh:
                self.assertEqual(json.load(fh)["statusLine"]["command"],
                                 "someone-elses")


if __name__ == "__main__":
    unittest.main()
