#!/usr/bin/env python3
"""Render the status line without a real Claude Code session.

Examples:
  python3 -m uma_statusline.preview --state working --context 62 --columns 100
  python3 -m uma_statusline.preview --sheet          # every frame, every state
  python3 -m uma_statusline.preview --watch          # live animation (Ctrl-C)
"""

import argparse
import os
import sys
import time

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from uma_statusline import frames, layout, statusline, theme
else:
    from . import frames, layout, statusline, theme

STYLES = ("braille", "block")


def _ctx(args):
    return {
        "session_id": None,
        "model_name": args.model,
        "current_dir": args.cwd,
        "context_used_percent": args.context,
    }


def _render_state(args, state_name, now, color):
    """Return every row: the info row plus 1 or 8 mascot rows."""
    row1 = layout.build_row1(
        args.model, layout.shorten_home(args.cwd), args.branch,
        args.context, args.columns,
    )
    rows = [statusline._paint_row1(row1, color)]
    if statusline.use_tall(args.columns, args.style, args.height, args.pixel_mode):
        rows.extend(statusline.render_tall_rows(
            state_name, now, args.columns, color, args.pixel_mode))
    else:
        rows.append(statusline.render_row2(
            state_name, now, args.columns, color, mascot_style=args.style))
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="Opus")
    parser.add_argument("--cwd", default=os.getcwd())
    parser.add_argument("--branch", default="feature/uma-status",
                        help="git branch to display ('' for none)")
    parser.add_argument("--context", type=float, default=62)
    parser.add_argument("--state", default="working",
                        choices=sorted(frames.LABELS))
    parser.add_argument("--columns", type=int, default=100)
    parser.add_argument("--style", default=theme.MASCOT_STYLE, choices=STYLES,
                        help="mascot rendering method to preview")
    parser.add_argument("--height", default=theme.MASCOT_HEIGHT,
                        choices=("short", "tall"),
                        help="1-row mascot or the 8-row sprite")
    parser.add_argument("--pixel-mode", dest="pixel_mode",
                        default=theme.PIXEL_MODE,
                        choices=("halfblock", "braille"),
                        help="encoding for imported PNG art")
    parser.add_argument("--mono", action="store_true", help="disable color")
    parser.add_argument("--sheet", action="store_true",
                        help="print a frame sheet of all states and frames")
    parser.add_argument("--watch", action="store_true",
                        help="animate continuously until Ctrl-C")
    args = parser.parse_args(argv)
    if args.branch == "":
        args.branch = None
    color = not args.mono and theme.color_enabled()

    if args.sheet:
        print("Idle:")
        print("\n".join(_render_state(args, "idle", 0, color)), end="\n\n")
        for i in range(len(frames.RUN_SPRITES)):
            print("Run %d:" % (i + 1))
            rows = _render_state(args, "working", i * theme.FRAME_DURATION, color)
            print("\n".join(rows), end="\n\n")
        for extra in ("waiting", "error"):
            print("%s:" % extra.capitalize())
            print("\n".join(_render_state(args, extra, 0, color)), end="\n\n")
        return 0

    if args.watch:
        try:
            while True:
                rows = _render_state(args, args.state, time.time(), color)
                body = "\n".join("\033[2K" + r for r in rows)
                sys.stdout.write(body + "\r" + "\033[A" * (len(rows) - 1))
                sys.stdout.flush()
                time.sleep(theme.FRAME_DURATION / 2)
        except KeyboardInterrupt:
            print("\n")
        return 0

    print("\n".join(_render_state(args, args.state, time.time(), color)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
