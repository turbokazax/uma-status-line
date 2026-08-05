"""Convert logical dot matrices into Unicode Braille strings.

A Braille cell is 2 dots wide x 4 dots tall. A matrix is a list of up to
4 strings where '#' marks a lit dot and anything else is off.
"""

_BRAILLE_BASE = 0x2800

# (row, col-within-cell) -> bit value, per the Unicode Braille layout.
_DOT_BITS = {
    (0, 0): 0x01, (1, 0): 0x02, (2, 0): 0x04, (3, 0): 0x40,
    (0, 1): 0x08, (1, 1): 0x10, (2, 1): 0x20, (3, 1): 0x80,
}


def matrix_to_braille(rows, on="#"):
    """Render a dot matrix (<=4 rows) as a single line of Braille chars."""
    rows = list(rows)[:4]
    width = max((len(r) for r in rows), default=0)
    if width % 2:
        width += 1
    rows = [r.ljust(width) for r in rows]
    while len(rows) < 4:
        rows.append(" " * width)

    cells = []
    for x in range(0, width, 2):
        code = 0
        for (ry, rx), bit in _DOT_BITS.items():
            if rows[ry][x + rx] == on:
                code |= bit
        cells.append(chr(_BRAILLE_BASE + code))
    return "".join(cells)


def matrix_to_braille_lines(rows, on="#"):
    """Render a dot matrix of any height as one Braille line per 4 dot rows."""
    rows = list(rows)
    return [matrix_to_braille(rows[i:i + 4], on) for i in range(0, len(rows), 4)]
