import re
import unittest

from uma_statusline import layout, statusline, theme
from uma_statusline.frames import mascot_segments

ANSI = re.compile(r"\033\[[0-9;]*m")

WIDTHS = [40, 44, 45, 60, 69, 70, 80, 99, 100, 120, 160]


class ContextBarTest(unittest.TestCase):
    def test_zero(self):
        bar, pct, style = layout.context_bar(0)
        self.assertEqual(bar, theme.BAR_EMPTY * theme.BAR_WIDTH)
        self.assertEqual(pct, "0%")
        self.assertEqual(style, "context_normal")

    def test_fifty(self):
        bar, _, _ = layout.context_bar(50, width=12)
        self.assertEqual(bar.count(theme.BAR_FILL), 6)

    def test_hundred(self):
        bar, pct, style = layout.context_bar(100)
        self.assertEqual(bar, theme.BAR_FILL * theme.BAR_WIDTH)
        self.assertEqual(style, "context_critical")

    def test_clamping(self):
        self.assertEqual(layout.context_bar(-5)[1], "0%")
        self.assertEqual(layout.context_bar(150)[1], "100%")

    def test_missing(self):
        bar, pct, style = layout.context_bar(None)
        self.assertEqual(pct, "--%")
        self.assertEqual(style, "muted")
        self.assertNotIn(theme.BAR_FILL, bar)

    def test_bad_type(self):
        self.assertEqual(layout.context_bar("lots")[1], "--%")

    def test_widths(self):
        for width in (1, 6, 8, 12, 40):
            bar, _, _ = layout.context_bar(50, width=width)
            self.assertEqual(len(bar), width)

    def test_thresholds(self):
        self.assertEqual(layout.context_bar(59)[2], "context_normal")
        self.assertEqual(layout.context_bar(60)[2], "context_warning")
        self.assertEqual(layout.context_bar(80)[2], "context_high")
        self.assertEqual(layout.context_bar(90)[2], "context_critical")


class PathTest(unittest.TestCase):
    def test_home_replacement(self):
        self.assertEqual(
            layout.shorten_home("/home/u/projects/x", home="/home/u"),
            "~/projects/x")

    def test_home_itself(self):
        self.assertEqual(layout.shorten_home("/home/u", home="/home/u"), "~")

    def test_not_under_home(self):
        self.assertEqual(layout.shorten_home("/etc", home="/home/u"), "/etc")

    def test_no_partial_prefix_match(self):
        self.assertEqual(
            layout.shorten_home("/home/user2/x", home="/home/u"),
            "/home/user2/x")

    def test_variants_keep_basename(self):
        variants = layout._path_variants("~/projects/example")
        self.assertIn("example", variants[-1])
        for v in variants:
            self.assertIn("example", v)

    def test_root(self):
        self.assertEqual(layout._path_variants("/")[-1], "/")

    def test_unicode_path(self):
        variants = layout._path_variants("~/проекты/пример")
        self.assertEqual(variants[-1], "пример")


class ResponsiveTest(unittest.TestCase):
    def test_row1_fits_all_widths(self):
        for width in WIDTHS:
            for branch in ("feature/uma-status-with-long-name", None):
                for pct in (0, 62, None):
                    row = layout.build_row1(
                        "Opus", "~/projects/storefront-application",
                        branch, pct, width)
                    self.assertLessEqual(
                        layout.visible_len(row), width,
                        "overflow at width=%d" % width)

    def test_row2_fits_all_widths(self):
        for width in WIDTHS:
            for state in ("idle", "working", "waiting", "error"):
                mascot = mascot_segments(state, 3, compact=width < 70)
                row = layout.build_row2(mascot, width)
                self.assertLessEqual(layout.visible_len(row), width)

    def test_git_omitted_when_none(self):
        row = layout.build_row1("Opus", "~/x", None, 50, 120)
        self.assertNotIn("git", "".join(t for _, t in row))

    def test_wide_has_all_segments(self):
        row = layout.build_row1("Opus", "~/projects/app", "main", 62, 120)
        text = "".join(t for _, t in row)
        for expected in ("Opus", "~/projects/app", "git: main", "CTX", "62%"):
            self.assertIn(expected, text)

    def test_block_style_row2_fits_all_widths(self):
        for width in WIDTHS:
            for state in ("idle", "working", "waiting", "error"):
                row2 = statusline.render_row2(
                    state, 2, width, color=True, mascot_style="block")
                self.assertLessEqual(
                    len(ANSI.sub("", row2)), width,
                    "block style overflow at width=%d state=%s" % (width, state))

    def test_very_narrow_keeps_model_and_pct(self):
        row = layout.build_row1("Opus", "~/projects/app", "main", 67, 40)
        text = "".join(t for _, t in row)
        self.assertIn("Opus", text)
        self.assertIn("67%", text)


if __name__ == "__main__":
    unittest.main()
