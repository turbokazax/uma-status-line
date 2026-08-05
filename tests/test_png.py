import os
import struct
import sys
import tempfile
import unittest
import zlib

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))

import png as conv  # noqa: E402

W, H = 4, 4
HAIR = (247, 92, 158)


def write_png(path, width, height, pixels, ctype=6):
    """pixels: (x, y) -> RGBA tuple."""
    rows = []
    for y in range(height):
        line = bytearray(b"\x00")
        for x in range(width):
            r, g, b, a = pixels(x, y)
            if ctype == 6:
                line += bytes((r, g, b, a))
            elif ctype == 2:
                line += bytes((r, g, b))
            elif ctype == 0:
                line += bytes((r,))
        rows.append(bytes(line))

    def chunk(tag, data):
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c))

    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n"
                 + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8,
                                              ctype, 0, 0, 0))
                 + chunk(b"IDAT", zlib.compress(b"".join(rows)))
                 + chunk(b"IEND", b""))


class DecodeTest(unittest.TestCase):
    def test_rgba_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "a.png")
            write_png(p, W, H, lambda x, y: HAIR + (255,) if x < 2 else (0, 0, 0, 0))
            width, height, rgba = conv.read_png_rgba(p)
            self.assertEqual((width, height), (W, H))
            self.assertEqual(tuple(rgba[0:4]), HAIR + (255,))
            self.assertEqual(rgba[2 * 4 + 3], 0)

    def test_rgb_without_alpha_channel_is_opaque(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "a.png")
            write_png(p, W, H, lambda x, y: HAIR + (255,), ctype=2)
            _, _, rgba = conv.read_png_rgba(p)
            self.assertEqual(tuple(rgba[0:4]), HAIR + (255,))

    def test_grayscale(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "a.png")
            write_png(p, W, H, lambda x, y: (9, 9, 9, 255), ctype=0)
            _, _, rgba = conv.read_png_rgba(p)
            self.assertEqual(tuple(rgba[0:4]), (9, 9, 9, 255))

    def test_rejects_non_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "a.png")
            with open(p, "wb") as fh:
                fh.write(b"not a png at all")
            with self.assertRaises(ValueError):
                conv.read_png_rgba(p)


if __name__ == "__main__":
    unittest.main()
