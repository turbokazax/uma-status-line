"""Render the imported PNG sprite art (uma_statusline/sprite_art.py).

Two encodings, trading resolution against colour fidelity:

    braille    2x4 pixels per cell. Highest shape resolution, but a terminal
               cell carries exactly one foreground colour, so all 8 dots in a
               cell share the dominant colour of that block.
    halfblock  1x2 pixels per cell, drawn as U+2580 with foreground = top
               pixel and background = bottom pixel. Every pixel keeps its own
               colour. Half the shape resolution, twice the rows.

Colour comes from the source pixels, not from the theme palette; truecolor
when the terminal advertises it, nearest xterm-256 otherwise.
"""

import collections

from . import theme
from .braille import matrix_to_braille

try:
    from . import sprite_art
except ImportError:      # no art imported yet
    sprite_art = None

UPPER_HALF = "▀"
LOWER_HALF = "▄"
# A transparent pixel must not be a space: Claude Code trims leading whitespace
# per row, so rows would each shift left by their own transparent-pixel count
# and the sprite would come apart. This is why Braille never had the problem -
# its blank glyph already is U+2800.
BLANK = theme.BLANK
_RESET = "\033[0m"
_ALPHA_CUTOFF = 128
# Below this luminance a colour is treated as outline, not as the cell's subject.
OUTLINE_LUMA = 40


def available():
    """The renderers pack 2x4 (Braille) or 1x2 (half-block) pixels per cell and
    index those blocks unguarded, so art that does not divide evenly would
    crash. Reject it here instead, and let the caller fall back."""
    if sprite_art is None or not getattr(sprite_art, "IMAGES", None):
        return False
    if sprite_art.WIDTH % 2 or sprite_art.HEIGHT % 4:
        return False
    expected = sprite_art.WIDTH * sprite_art.HEIGHT * 4
    return all(len(img) == expected for img in sprite_art.IMAGES)


def braille_size():
    return sprite_art.WIDTH // 2, sprite_art.HEIGHT // 4


def halfblock_size():
    return sprite_art.WIDTH, sprite_art.HEIGHT // 2


def cells_and_rows(mode):
    return halfblock_size() if mode == "halfblock" else braille_size()


def frame_index(state, now, frames=None):
    """Animate only while working; every other state holds the first frame."""
    if state != "working":
        return 0
    frames = frames or len(sprite_art.SEQUENCE)
    return theme.frame_index(now, frames)


def _px(rgba, width, x, y):
    o = (y * width + x) * 4
    return rgba[o], rgba[o + 1], rgba[o + 2], rgba[o + 3]


def _luma(rgb):
    return (rgb[0] * 299 + rgb[1] * 587 + rgb[2] * 114) // 1000


def pick_cell_color(votes, floor=OUTLINE_LUMA):
    """Choose one colour for a Braille cell from its lit pixels.

    Plain most-common loses: pixel art outlines are near-black and often out-
    number the interior inside a 2x4 block, which blanks the whole cell against
    a dark terminal. Prefer the most common colour that is actually visible,
    and fall back to the outline only when the cell is nothing but outline.
    """
    if not votes:
        return None
    visible = [(n, c) for c, n in votes.items() if _luma(c) >= floor]
    if visible:
        return max(visible)[1]
    return votes.most_common(1)[0][0]


def render_braille(rgba, width, height, color, truecolor):
    """One line per 4 pixel rows. Cell colour is the most common colour among
    that cell's lit pixels - one colour per cell is the hard ANSI limit."""
    lines = []
    for cy in range(0, height, 4):
        matrix = ["".join(
            "#" if _px(rgba, width, x, cy + dy)[3] >= _ALPHA_CUTOFF else "."
            for x in range(width)) for dy in range(4)]
        glyphs = matrix_to_braille(matrix)
        if not color:
            lines.append(glyphs)
            continue

        out = []
        for cx in range(0, width, 2):
            votes = collections.Counter()
            for dy in range(4):
                for dx in range(2):
                    r, g, b, a = _px(rgba, width, cx + dx, cy + dy)
                    if a >= _ALPHA_CUTOFF:
                        votes[(r, g, b)] += 1
            glyph = glyphs[cx // 2]
            rgb = pick_cell_color(votes)
            out.append(glyph if rgb is None
                       else theme.fg_rgb(rgb, truecolor) + glyph + _RESET)
        lines.append("".join(out))
    return lines


def render_halfblock(rgba, width, height, color, truecolor):
    """One line per 2 pixel rows. Foreground paints the top pixel, background
    the bottom, so both keep their own colour. Transparent pixels are left
    unpainted rather than filled, so the terminal background shows through."""
    lines = []
    for cy in range(0, height, 2):
        out = []
        for x in range(width):
            tr, tg, tb, ta = _px(rgba, width, x, cy)
            br, bg, bb, ba = _px(rgba, width, x, cy + 1)
            top = ta >= _ALPHA_CUTOFF
            bottom = ba >= _ALPHA_CUTOFF
            if not top and not bottom:
                out.append(BLANK)
            elif not color:
                out.append(UPPER_HALF if top and not bottom
                           else LOWER_HALF if bottom and not top else "█")
            elif top and bottom:
                out.append(theme.fg_rgb((tr, tg, tb), truecolor)
                           + theme.bg_rgb((br, bg, bb), truecolor)
                           + UPPER_HALF + _RESET)
            elif top:
                out.append(theme.fg_rgb((tr, tg, tb), truecolor)
                           + UPPER_HALF + _RESET)
            else:
                out.append(theme.fg_rgb((br, bg, bb), truecolor)
                           + LOWER_HALF + _RESET)
        lines.append("".join(out))
    return lines


def mascot_lines(state, now, color=True, truecolor=None, mode=None):
    """Return the sprite as painted strings, one per terminal row."""
    if not available():
        return []
    mode = mode or theme.PIXEL_MODE
    truecolor = theme.truecolor_enabled() if truecolor is None else truecolor
    rgba = sprite_art.frame(frame_index(state, now))
    render = render_halfblock if mode == "halfblock" else render_braille
    return render(rgba, sprite_art.WIDTH, sprite_art.HEIGHT, color, truecolor)
