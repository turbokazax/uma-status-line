"""Mascot rendering, Method B: half-block Unicode dot-art (▀ ▄ █ · candidates
from CLAUDE.md's Method B list).

Trade-off vs Braille (Method A): only 2 pixel-rows tall instead of 4 (▀/▄
split a cell top/bottom), but each pixel gets its own 256-color foreground
*and* the unused half can carry an independent background color - two true
colors per cell where a Braille cell is stuck with one. Shape still reads
in monochrome because ▀/▄/█/space alone encode which half is lit.

A frame is a fixed-length list of (top_zone, bottom_zone) columns, zone
names are theme.py palette keys (or None for "off"). Same silhouette
grammar as frames.py: ears, head, body, two legs, tail - side profile,
facing right.
"""

from . import theme

# Fixed torso, shared by every state (5 columns): tail, ear+head x2, body x2.
_TAIL = (None, "block_tail")
_EARHEAD = ("block_ear", "block_body")
_BODY = (None, "block_body")
_TORSO = [_TAIL, _EARHEAD, _EARHEAD, _BODY, _BODY]

# 3 leg-slot columns per state, using the top/bottom split to place a hoof
# on the ground (bottom pixel) or lifted mid-stride (top pixel) - the same
# 2 colors keep meaning consistently across every frame.
_LEGS_IDLE = [(None, None), (None, "block_leg1"), (None, "block_leg2")]
_LEGS_RUN = [
    [(None, "block_leg1"), (None, None), ("block_leg2", None)],   # reach
    [("block_leg1", None), (None, None), ("block_leg2", None)],   # tuck
    [("block_leg1", None), (None, None), (None, "block_leg2")],   # push
    [(None, "block_leg1"), ("block_leg2", None), ("block_sparkle", None)],  # extend
]

_CORE_IDLE = _TORSO + _LEGS_IDLE
_CORE_RUN = [_TORSO + legs for legs in _LEGS_RUN]

SPRITE_CELLS = len(_CORE_IDLE)  # width of the compact (core-only) sprite,
                                # identical across idle and every run frame

LABELS = theme.LABELS


def frame_index(now, count=None):
    count = count or len(_CORE_RUN)
    return theme.frame_index(now, count)


def _columns_for(state, now):
    if state == "working":
        return _CORE_RUN[frame_index(now)]
    return _CORE_IDLE


def _paint_cell(top, bottom, color):
    if top is None and bottom is None:
        return " "
    if top is not None and bottom is not None and top == bottom:
        return theme.style_fg_bg(top, None, "█", color)
    if top is not None and bottom is None:
        return theme.style_fg_bg(top, None, "▀", color)
    if top is None and bottom is not None:
        return theme.style_fg_bg(bottom, None, "▄", color)
    return theme.style_fg_bg(top, bottom, "▀", color)


def render_sprite(state, now, color=True, compact=False):
    """Return (plain_text, painted_text) for just the sprite cells."""
    columns = list(_columns_for(state, now))
    if not compact:
        motion = "block_motion" if state == "working" else None
        columns = [(motion, None)] + columns
    plain = " " * len(columns)
    painted = "".join(_paint_cell(t, b, color) for t, b in columns)
    return plain, painted


def render(state, now, columns_budget, color=True, compact=False):
    """Return (plain_len, painted_text) fitted to columns_budget cells,
    optionally with a trailing state label. Trims trailing (least-essential)
    columns first if the sprite alone doesn't fit."""
    if columns_budget <= 0:
        return 0, ""
    label, label_style = LABELS.get(state, LABELS["unknown"])
    suffix = ("  " + label) if (theme.SHOW_LABELS and not compact and label) else ""

    cells = list(_columns_for(state, now))
    if not compact:
        motion = "block_motion" if state == "working" else None
        cells = [(motion, None)] + cells

    while len(cells) + len(suffix) > columns_budget and len(cells) > 1:
        cells.pop()  # drop from the trailing (least essential) end first
        if len(suffix) and len(cells) + len(suffix) > columns_budget:
            suffix = ""

    painted = "".join(_paint_cell(t, b, color) for t, b in cells)
    if suffix:
        painted += theme.style(label_style, suffix, color)
    return len(cells) + len(suffix), painted
