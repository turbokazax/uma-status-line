#!/usr/bin/env python3
"""EXPERIMENTAL statusLine command for the Kitty graphics prototype
(Method C). NOT installed by default and NOT wired up by scripts/install.py
- point Claude Code's `statusLine.command` at this manually, temporarily,
to walk the "Kitty Graphics Experiment" test matrix in CLAUDE.md.

Row one reuses the production renderer (layout/git/state). Rows two through
five are a real 96x64 RGBA bitmap placed into a 12x4 terminal-cell rectangle
via the Kitty graphics protocol. The four reserved rows matter: a 64px-tall
image squeezed into one text row loses every detail it has.

Config (all optional):
    UMA_KITTY=0                disable the image, use the text mascot
    UMA_KITTY_COLS=12          placement width in cells
    UMA_KITTY_ROWS=4           placement height in cells
    UMA_KITTY_FRAME_SECONDS=1  animation frame duration
    UMA_KITTY_DEBUG=1          diagnostics on stderr

Revert instantly: point statusLine.command back at statusline.py, or run
scripts/uninstall.py if you installed the real thing first.
"""

import base64
import hashlib
import json
import os
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import kitty_sprite  # noqa: E402
from uma_statusline import git_info, layout, statusline, theme  # noqa: E402

SOURCE_WIDTH = kitty_sprite.W
SOURCE_HEIGHT = kitty_sprite.H
EXPECTED_BYTES = SOURCE_WIDTH * SOURCE_HEIGHT * 4

MASCOT_INDENT = 0
MIN_DISPLAY_COLS = 8  # narrower than this the chibi is mush -> text fallback
CHUNK = 4096


def _env_int(name, default, minimum=1):
    try:
        value = int(os.environ[name])
    except (KeyError, TypeError, ValueError):
        return default
    return value if value >= minimum else default


def _env_float(name, default):
    try:
        value = float(os.environ[name])
    except (KeyError, TypeError, ValueError):
        return default
    return value if value > 0 else default


KITTY_ENABLED = os.environ.get("UMA_KITTY", "1") != "0"
DISPLAY_COLS = _env_int("UMA_KITTY_COLS", kitty_sprite.DISPLAY_COLS)
DISPLAY_ROWS = _env_int("UMA_KITTY_ROWS", kitty_sprite.DISPLAY_ROWS)
FRAME_SECONDS = _env_float("UMA_KITTY_FRAME_SECONDS", 1.0)
DEBUG = os.environ.get("UMA_KITTY_DEBUG") == "1"


def _log(message):
    if DEBUG:
        sys.stderr.write("uma-kitty: %s\n" % (message,))


def stable_numeric_id(session_id, namespace):
    """Process-independent id so redraws replace instead of accumulating,
    and concurrent sessions never clobber each other's image."""
    raw = ("%s:%s" % (namespace, session_id or "no-session")).encode("utf-8", "replace")
    value = int.from_bytes(hashlib.blake2s(raw, digest_size=4).digest(), "big")
    return max(1, value & 0x7FFFFFFF)


def select_frame(state, now):
    """Only `working` animates; every other state maps to the idle pose."""
    if state != "working":
        return "idle"
    index = int(now / FRAME_SECONDS) % len(kitty_sprite.FRAME_ORDER)
    return kitty_sprite.FRAME_ORDER[index]


def _escape(ctrl, payload=""):
    return "\033_G%s;%s\033\\" % (ctrl, payload)


def encode_kitty_transmission(rgba, image_id, placement_id, source_width,
                              source_height, display_cols, display_rows):
    """a=T transmit+display, f=32 raw RGBA, C=1 leaves the cursor alone so the
    caller reserves rows itself with plain newlines."""
    expected = source_width * source_height * 4
    if len(rgba) != expected:
        raise ValueError("frame is %d bytes, expected %d" % (len(rgba), expected))
    payload = base64.standard_b64encode(rgba).decode("ascii")
    ctrl = ("a=T,f=32,s=%d,v=%d,i=%d,p=%d,c=%d,r=%d,C=1,q=2"
            % (source_width, source_height, image_id, placement_id,
               display_cols, display_rows))
    chunks = [payload[i:i + CHUNK] for i in range(0, len(payload), CHUNK)] or [""]
    out = []
    for i, chunk in enumerate(chunks):
        more = 1 if i < len(chunks) - 1 else 0
        prefix = "%s,m=%d" % (ctrl, more) if i == 0 else "m=%d" % more
        out.append(_escape(prefix, chunk))
    return "".join(out)


def delete_placement(image_id, placement_id):
    """Drop only this session's placement."""
    return _escape("a=d,d=i,i=%d,p=%d,q=2" % (image_id, placement_id))


def display_rect(columns, indent=MASCOT_INDENT):
    """(cols, rows) for the placement, or None when the pane is too narrow.
    Never shrinks the row count - that is what made the old version unreadable."""
    available = max(0, columns - indent)
    if available >= DISPLAY_COLS:
        return DISPLAY_COLS, DISPLAY_ROWS
    if available >= MIN_DISPLAY_COLS:
        return available, DISPLAY_ROWS
    return None


def build_status_rows(info_line, image_escape, indent=MASCOT_INDENT, rows=None):
    """One info row plus `rows` mascot rows. Reserved rows carry a space in
    case Claude Code drops completely empty lines."""
    rows = DISPLAY_ROWS if rows is None else rows
    return [info_line, " " * indent + image_escape] + [" "] * max(0, rows - 1)


def main():
    try:
        try:
            data = json.load(sys.stdin)
        except Exception:
            data = {}
        ctx = statusline.parse_input(data)
        columns = statusline.get_columns()
        now = time.time()
        color = theme.color_enabled()

        cwd = ctx.get("current_dir") or os.getcwd()
        session_id = ctx.get("session_id")
        session_state = statusline.resolve_state(session_id, now)
        info_line = statusline._paint_row1(layout.build_row1(
            ctx.get("model_name"), layout.shorten_home(cwd),
            git_info.git_branch(cwd), ctx.get("context_used_percent"),
            columns), color)

        image_id = stable_numeric_id(session_id, "uma-image")
        placement_id = stable_numeric_id(session_id, "uma-placement")
        rect = display_rect(columns) if KITTY_ENABLED else None

        rows = None
        if rect:
            try:
                rgba = kitty_sprite.build_frame(select_frame(session_state, now))
                escape = encode_kitty_transmission(
                    rgba, image_id=image_id, placement_id=placement_id,
                    source_width=SOURCE_WIDTH, source_height=SOURCE_HEIGHT,
                    display_cols=rect[0], display_rows=rect[1])
                rows = build_status_rows(info_line, escape, rows=rect[1])
            except Exception as exc:
                _log("sprite failed: %r" % (exc,))

        if rows is None:
            # Disabled, too narrow, or broken: clear any stale placement and
            # fall back to the production one-row text mascot.
            rows = [info_line,
                    delete_placement(image_id, placement_id)
                    + statusline.render_row2(session_state, now, columns, color)]

        sys.stdout.write("\n".join(rows) + "\n")
    except Exception as exc:  # never break Claude Code's interface
        _log("renderer failed: %r" % (exc,))
        sys.stdout.write("Claude\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
