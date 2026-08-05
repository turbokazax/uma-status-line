"""Mascot frames and time-based frame selection.

The horse-girl is an original chibi silhouette, facing right: two ear dots
on top, a round head, a ponytail trailing behind (left), a compact body,
and legs whose stride alternates across the running frames. Frames are
authored as 4-row dot matrices ('#' = lit dot) and converted to Braille
at import time, so the art stays readable and editable in source.

Each frame is a list of (style_name, text) segments so the renderer can
color regions independently and measure visible width without ANSI codes.
"""

from . import theme
from .braille import matrix_to_braille

# --- sprite matrices (24 dots wide = 12 terminal cells) ----------------------

_IDLE = [
    "...........#..#.........",
    ".......#..######........",
    "......##.########.......",
    "...........#..#.........",
]

# Running: leaning forward, ponytail streaming, legs alternating.
_RUN = [
    [  # reach - stride wide open
        ".............#..#.......",
        "....#####...######......",
        "........###########.....",
        "..........#.....#..#....",
    ],
    [  # tuck - legs gathered under body, mid-flight
        ".............#..#.......",
        "......###..########.....",
        ".........############...",
        ".............##.........",
    ],
    [  # push - back leg driving
        ".............#..#.......",
        ".....####..#######......",
        "........###########.....",
        "...........#...#.#......",
    ],
    [  # extend - ponytail whipping high
        "....##.......#..#.......",
        "......###.########......",
        ".........##########.....",
        "...........#...#........",
    ],
]

SPRITE_CELLS = 12  # every sprite renders to exactly this many cells

IDLE_SPRITE = matrix_to_braille(_IDLE)
RUN_SPRITES = [matrix_to_braille(m) for m in _RUN]

# Motion lines and sparkles vary per frame; all are width-stable.
_MOTION = ["⠂⠒⠐ ", " ⠂⠒⠐", "⠐⠒⠂ ", " ⠐⠒⠂"]
_SPARKLE = [" ✦", "✦ ", " ✧", "✧ "]

LABELS = theme.LABELS


def frame_index(now, count=None):
    count = count or len(RUN_SPRITES)
    return theme.frame_index(now, count)


def mascot_segments(state, now, compact=False):
    """Return row-two segments for a state. Running frames are chosen from
    wall-clock time so a fresh process per refresh still animates."""
    if state == "working":
        i = frame_index(now)
        segments = [("character", RUN_SPRITES[i])]
        if not compact:
            segments.insert(0, ("motion", _MOTION[i]))
            segments.append(("sparkle", _SPARKLE[i]))
    else:
        segments = [("character", IDLE_SPRITE)]
        if not compact:
            segments.insert(0, ("motion", "    "))
            segments.append(("sparkle", "  "))

    if theme.SHOW_LABELS and not compact:
        label, style_name = LABELS.get(state, LABELS["unknown"])
        if label:
            segments.append(("label:" + style_name, "  " + label))
    return segments
