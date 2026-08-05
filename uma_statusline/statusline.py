#!/usr/bin/env python3
"""Claude Code status-line renderer.

Reads one JSON object from stdin and prints the status rows to stdout: one
info row plus the mascot. The mascot is 1 row by default; with --tall it is
whatever the active art needs - see uma_statusline.pixel_sprite for the
imported PNG geometry. Must exit 0 and stay quiet on stderr no matter what
arrives.
"""

import json
import os
import sys
import time

if __package__ in (None, ""):  # executed by path (installed layout)
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from uma_statusline import (block_sprite, frames, git_info, layout,
                                pixel_sprite, state, tall_frames, theme)
else:
    from . import (block_sprite, frames, git_info, layout, pixel_sprite, state,
                   tall_frames, theme)


def parse_input(data):
    """Normalize Claude Code's status-line JSON. Every field optional."""
    if not isinstance(data, dict):
        data = {}

    def _get(path, expect):
        node = data
        for key in path:
            if not isinstance(node, dict):
                return None
            node = node.get(key)
        return node if isinstance(node, expect) else None

    percent = _get(("context_window", "used_percentage"), (int, float))
    if percent is not None:
        # bool is an int; an arbitrary-precision int overflows float(). Either
        # would otherwise escape and collapse the whole status line to a stub.
        try:
            percent = float(percent)
        except (TypeError, ValueError, OverflowError):
            percent = None
    return {
        "session_id": _get(("session_id",), str),
        "model_name": _get(("model", "display_name"), str),
        "current_dir": _get(("workspace", "current_dir"), str)
        or _get(("cwd",), str),
    "context_used_percent": percent,
    }


def get_columns(env=None):
    env = os.environ if env is None else env
    try:
        cols = int(env.get("COLUMNS", ""))
        if cols > 0:
            return cols
    except (TypeError, ValueError):
        pass
    return 80


def resolve_state(session_id, now):
    current, updated_at = state.read_state(session_id)
    if current == "unknown":
        current = "idle"  # before hooks have fired, show the calm frame
    if (
        current == "working"
        and theme.STALE_WORKING_SECONDS
        and updated_at
        and now - updated_at > theme.STALE_WORKING_SECONDS
    ):
        current = "idle"
    return current


def _paint_row1(segments, color):
    out = []
    for style_name, text in segments:
        if style_name.startswith("label:"):
            style_name = style_name.split(":", 1)[1]
        elif style_name == "character":
            style_name = "mascot_primary"
        out.append(theme.style(style_name, text, color) if style_name else text)
    return "".join(out)


def render_row2(session_state, now, columns, color, mascot_style=None):
    """Render row two using the configured mascot rendering method."""
    mascot_style = mascot_style or theme.MASCOT_STYLE
    if mascot_style == "block":
        indent = layout.row2_indent(columns)
        budget = max(0, columns - indent)
        _, painted = block_sprite.render(
            session_state, now, budget, color, compact=columns < 70)
        return theme.BLANK * indent + painted
    mascot = frames.mascot_segments(session_state, now, compact=columns < 70)
    return _paint_row1(layout.build_row2(mascot, columns), color)


def tall_width(mode=None):
    """Cells the tall mascot needs: imported PNG art if present, else the
    hand-authored Braille sprite."""
    if pixel_sprite.available():
        return pixel_sprite.cells_and_rows(mode or theme.PIXEL_MODE)[0]
    return tall_frames.SPRITE_CELLS


def use_tall(columns, mascot_style=None, height=None, mode=None):
    """The tall sprite needs the configuration, a Braille-style mascot (Method
    B draws its own), and enough width to render without truncation."""
    height = theme.MASCOT_HEIGHT if height is None else height
    mascot_style = mascot_style or theme.MASCOT_STYLE
    if height != "tall" or mascot_style == "block":
        return False
    return columns >= max(theme.TALL_MIN_COLUMNS, tall_width(mode))


def render_tall_rows(session_state, now, columns, color, mode=None):
    """The mascot rows, indented so every row lines up under one edge.

    Imported PNG art wins when present: it carries real per-pixel colour, so it
    is painted here rather than routed through the named-style path.
    """
    indent = min(layout.row2_indent(columns),
                 max(0, columns - tall_width(mode)))
    if pixel_sprite.available():
        # Non-whitespace indent for the same reason the sprite uses one: a
        # leading run of spaces is trimmed away and the sprite loses its offset.
        pad = theme.BLANK * indent
        return [pad + line for line in
                pixel_sprite.mascot_lines(session_state, now, color, mode=mode)]
    return [theme.BLANK * indent + _paint_row1(segments, color)
            for segments in tall_frames.mascot_rows(session_state, now)]


def render(ctx, columns, now=None, color=None):
    """Return every status row as a string: row one plus the mascot rows."""
    now = time.time() if now is None else now
    color = theme.color_enabled() if color is None else color

    cwd = ctx.get("current_dir") or os.getcwd()
    cwd_display = layout.shorten_home(cwd)
    branch = git_info.git_branch(cwd)
    session_state = resolve_state(ctx.get("session_id"), now)

    row1 = layout.build_row1(
        ctx.get("model_name"), cwd_display, branch,
        ctx.get("context_used_percent"), columns,
    )
    rows = [_paint_row1(row1, color)]
    if use_tall(columns):
        rows.extend(render_tall_rows(session_state, now, columns, color))
    else:
        rows.append(render_row2(session_state, now, columns, color))
    return rows


def main():
    try:
        try:
            data = json.load(sys.stdin)
        except Exception:
            data = {}
        if "--tall" in sys.argv:
            theme.MASCOT_HEIGHT = "tall"
        for flag, mode in (("--braille", "braille"), ("--halfblock", "halfblock")):
            if flag in sys.argv:
                theme.PIXEL_MODE = mode
        rows = render(parse_input(data), get_columns())
        sys.stdout.write("\n".join(rows) + "\n")
    except Exception:
        # Fail quietly with a minimal, valid two-line status.
        sys.stdout.write("Claude\n\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
