"""Theme and configuration. All palette/tuning choices live here, isolated
from rendering logic. Colors are 256-color ANSI codes (monochrome fallback
is automatic when color is disabled)."""

import os

# --- palette (256-color codes) ----------------------------------------------
PALETTE_256 = {
    "model": 51,             # cyan
    "directory": 183,        # soft violet
    "git": 114,              # green
    "separator": 240,        # dim gray
    "context_normal": 114,
    "context_warning": 214,
    "context_high": 208,
    "context_critical": 196,
    "mascot_primary": 211,   # pink
    "mascot_secondary": 183, # violet
    "motion": 51,            # cyan speed lines
    "sparkle": 220,          # gold
    "idle_label": 245,
    "working_label": 211,
    "muted": 240,
    "error": 196,
    # Method B (block sprite) zone colors.
    "block_ear": 220,     # gold
    "block_body": 211,    # pink
    "block_tail": 183,    # violet
    "block_leg1": 51,     # cyan
    "block_leg2": 183,    # violet
    "block_motion": 51,
    "block_sparkle": 220,
}

# --- context bar -------------------------------------------------------------
BAR_WIDTH = 12
BAR_FILL = "█"
BAR_EMPTY = "░"
# (min_percent, style) checked top-down.
CTX_THRESHOLDS = [
    (90, "context_critical"),
    (80, "context_high"),
    (60, "context_warning"),
    (0, "context_normal"),
]

# --- animation ---------------------------------------------------------------
FRAME_DURATION = 1.0   # seconds per running frame; matches statusLine refreshInterval
SHOW_LABELS = True     # READY / DASH / WAIT / ERR labels on row two

# State labels shared by every mascot renderer (frames.py, block_sprite.py).
LABELS = {
    "idle": ("READY", "idle_label"),
    "working": ("DASH", "working_label"),
    "waiting": ("WAIT", "idle_label"),
    "error": ("ERR", "error"),
    "unknown": ("", "muted"),
}


def frame_index(now, count):
    """Which of `count` frames plays at wall-clock time `now`. Shared by every
    animated renderer (frames.py, block_sprite.py, pixel_sprite.py,
    tall_frames.py) so frame timing can't drift between them."""
    return int(now / FRAME_DURATION) % count

# Row-two height. "short" = the original 1-row sprite. "tall" = the 24x8-cell
# sprite, which makes the status area 9 rows total (1 info + 8 mascot).
MASCOT_HEIGHT = os.environ.get("UMA_STATUS_HEIGHT", "short")

# Per-row colours for the tall sprite, top to bottom. Braille is one colour per
# cell, so banding by row is the finest honest granularity.
TALL_ROW_STYLES = [
    "mascot_primary",    # ears + hair crown
    "mascot_primary",    # hair
    "mascot_primary",    # face + ponytail
    "mascot_secondary",  # jaw, neck, ponytail tip
    "mascot_secondary",  # torso + arms
    "sparkle",           # hips, tail, skirt flare
    "motion",            # thighs
    "motion",            # shins + boots
]

# Below this many columns the tall sprite is dropped for the 1-row version.
TALL_MIN_COLUMNS = 30

# Encoding for the imported PNG sprite art (uma_statusline/sprite_art.py):
#   "halfblock" - 1x2 px/cell, every pixel keeps its own colour, 2x the rows
#   "braille"   - 2x4 px/cell, sharper shape, one colour per 2x4 block
PIXEL_MODE = os.environ.get("UMA_STATUS_PIXEL_MODE", "halfblock")

# Mascot rendering method: "braille" (Method A, default) or "block" (Method B).
# Kitty graphics (Method C) is intentionally not selectable here - it stays an
# isolated experimental prototype under experimental/, never the installed default.
MASCOT_STYLE = os.environ.get("UMA_STATUS_STYLE", "braille")

# Treat a "working" state older than this many seconds as stale -> idle.
# Disabled (None) by default per spec until real interrupt behavior is observed.
STALE_WORKING_SECONDS = None

# --- true colour -------------------------------------------------------------
# Full-colour sprite art needs more than the 16 named theme entries. Truecolor
# when the terminal advertises it, nearest xterm-256 otherwise.
_RESET = "\033[0m"

# Claude Code trims leading whitespace from each status row, so a run of spaces
# used for indentation or for blank sprite cells disappears and the row shifts
# left. U+2800 is a printable one-cell glyph that renders as nothing.
BLANK = "\u2800"


def truecolor_enabled(env=None):
    env = os.environ if env is None else env
    if env.get("UMA_STATUS_NO_TRUECOLOR"):
        return False
    return env.get("COLORTERM", "") in ("truecolor", "24bit")


def rgb_to_256(rgb):
    """Nearest xterm-256 index: 6x6x6 colour cube, or the grey ramp when the
    channels are close enough that the cube would visibly tint it."""
    r, g, b = rgb
    if max(r, g, b) - min(r, g, b) < 12:
        grey = round((r + g + b) / 3)
        if grey < 8:
            return 16
        if grey > 248:
            return 231
        return 232 + round((grey - 8) / 247 * 23)
    def axis(v):
        # Cube levels are 0,95,135,175,215,255. Anything below 48 is nearer 0
        # than 95; above that the levels are evenly spaced 40 apart from 95, so
        # round to the nearest. max(1, ...) keeps v=48..74 off level 0, which it
        # already lost. Exact nearest for all 256 values bar the two ties (115,
        # 195), where either answer is equally correct.
        return 0 if v < 48 else min(5, max(1, round((v - 55) / 40.0)))
    ri, gi, bi = (axis(v) for v in (r, g, b))
    return 16 + 36 * ri + 6 * gi + bi


def fg_rgb(rgb, truecolor):
    if truecolor:
        return "\033[38;2;%d;%d;%dm" % rgb
    return "\033[38;5;%dm" % rgb_to_256(rgb)


def bg_rgb(rgb, truecolor):
    if truecolor:
        return "\033[48;2;%d;%d;%dm" % rgb
    return "\033[48;5;%dm" % rgb_to_256(rgb)


def color_enabled(env=None):
    env = os.environ if env is None else env
    if "NO_COLOR" in env or env.get("UMA_STATUS_NO_COLOR"):
        return False
    if env.get("TERM") == "dumb":
        return False
    return True


def style(name, text, enabled=True):
    """Wrap text in a palette color; plain text when color is off."""
    if not enabled or not text:
        return text
    code = PALETTE_256.get(name)
    if code is None:
        return text
    return "\033[38;5;%dm%s%s" % (code, text, _RESET)


def style_fg_bg(fg_name, bg_name, char, enabled=True):
    """One glyph with independent foreground/background 256-color, e.g. a
    half-block cell showing two different pixel colors in one cell."""
    if not enabled:
        return char
    parts = []
    fg = PALETTE_256.get(fg_name) if fg_name else None
    bg = PALETTE_256.get(bg_name) if bg_name else None
    if fg is not None:
        parts.append("38;5;%d" % fg)
    if bg is not None:
        parts.append("48;5;%d" % bg)
    if not parts:
        return char
    return "\033[%sm%s%s" % (";".join(parts), char, _RESET)


def context_style(percent):
    for threshold, name in CTX_THRESHOLDS:
        if percent >= threshold:
            return name
    return "context_normal"
