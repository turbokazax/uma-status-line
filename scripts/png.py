#!/usr/bin/env python3
"""Minimal pure-stdlib PNG reader: RGBA pixels in, no Pillow.

Used by scripts/import_sprite_art.py (and covered directly by
tests/test_png.py). Rejects anything this project's asset pipeline should
never produce - interlacing, non-8-bit depth, colour-key transparency -
loudly rather than silently, since a silent misdecode corrupts art with no
visible error.
"""

import struct
import zlib

ALPHA_CUTOFF = 128  # a pixel is "lit" at or above this alpha


def _unfilter(raw, width, height, bpp):
    stride = width * bpp
    out = bytearray()
    prev = bytearray(stride)
    pos = 0
    for _ in range(height):
        ftype = raw[pos]
        pos += 1
        line = bytearray(raw[pos:pos + stride])
        pos += stride
        if ftype == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pred) & 0xFF
        elif ftype != 0:
            raise ValueError("unsupported PNG filter %d" % ftype)
        out += line
        prev = line
    return bytes(out)


def read_png_rgba(path):
    """Return (width, height, rgba_bytes). Rejects anything this project's
    asset pipeline should never produce, loudly rather than silently."""
    with open(path, "rb") as fh:
        data = fh.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("%s is not a PNG" % path)

    idat = bytearray()
    palette = trns = None
    width = height = depth = ctype = interlace = None
    pos = 8
    while pos < len(data):
        length, tag = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            width, height, depth, ctype, _, _, interlace = struct.unpack(
                ">IIBBBBB", body)
        elif tag == b"PLTE":
            palette = body
        elif tag == b"tRNS":
            trns = body
        elif tag == b"IDAT":
            idat += body
        elif tag == b"IEND":
            break

    if depth != 8:
        raise ValueError("%s: bit depth %s, expected 8" % (path, depth))
    if interlace:
        raise ValueError("%s is interlaced; re-export without Adam7" % path)

    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(ctype)
    if channels is None:
        raise ValueError("%s: unsupported colour type %d" % (path, ctype))
    if ctype == 3 and not palette:
        raise ValueError("%s: indexed PNG with no PLTE chunk" % path)
    if ctype in (0, 2) and trns:
        # Colour-key transparency. Honouring it properly means comparing each
        # pixel against the key; silently dropping it would yield an opaque
        # background, which is exactly the failure this pipeline must not have.
        raise ValueError("%s: colour-key tRNS on colour type %d is not "
                         "supported - re-export with a real alpha channel"
                         % (path, ctype))

    flat = _unfilter(zlib.decompress(bytes(idat)), width, height, channels)

    rgba = bytearray()
    for i in range(width * height):
        px = flat[i * channels:(i + 1) * channels]
        if ctype == 6:
            rgba += px
        elif ctype == 2:
            rgba += px + b"\xff"
        elif ctype == 0:
            rgba += bytes([px[0]] * 3) + b"\xff"
        elif ctype == 4:
            rgba += bytes([px[0]] * 3) + bytes([px[1]])
        else:  # indexed
            idx = px[0]
            if idx * 3 + 3 > len(palette):
                # A short slice would append <3 bytes and shift every later
                # pixel, corrupting the image with no error at all.
                raise ValueError("%s: palette index %d exceeds PLTE (%d entries)"
                                 % (path, idx, len(palette) // 3))
            rgba += palette[idx * 3:idx * 3 + 3]
            alpha = trns[idx] if trns and idx < len(trns) else 255
            rgba += bytes([alpha])
    return width, height, bytes(rgba)
