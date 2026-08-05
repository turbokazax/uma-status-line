import unittest

from uma_statusline.braille import matrix_to_braille


class BrailleTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(matrix_to_braille([]), "")

    def test_single_full_cell(self):
        self.assertEqual(matrix_to_braille(["##", "##", "##", "##"]), "⣿")

    def test_top_left_dot_only(self):
        self.assertEqual(matrix_to_braille(["#.", "..", "..", ".."]), "⠁")

    def test_odd_width_padded(self):
        # 3 dots wide -> 2 cells
        self.assertEqual(len(matrix_to_braille(["###"])), 2)

    def test_short_rows_padded(self):
        self.assertEqual(matrix_to_braille(["##"]), chr(0x2800 | 0x01 | 0x08))

    def test_width_is_half_dots(self):
        out = matrix_to_braille(["#" * 24] * 4)
        self.assertEqual(len(out), 12)


if __name__ == "__main__":
    unittest.main()
