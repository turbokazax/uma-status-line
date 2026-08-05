#!/usr/bin/env python3
"""EXPERIMENTAL: minimal Kitty graphics protocol probe (Method C).

Not part of the installed status line. Run manually inside cmux to see
whether the chibi sprite survives Claude Code's status-line redraw model.
Draws the same 96x64 frames as kitty_statusline.py into the same 12x4
terminal-cell rectangle, with the same stable image/placement ids.

Steps (per CLAUDE.md test order):
  python3 experimental/kitty_probe.py               # 1. draw the idle chibi
  python3 experimental/kitty_probe.py               # 2. redraw replaces in place
  python3 experimental/kitty_probe.py --frame run1  # 3. another pose, same slot
  python3 experimental/kitty_probe.py --delete      # 4. delete it explicitly
Then wire kitty_statusline.py in as a temporary statusLine command and walk
the remaining manual steps in CLAUDE.md ("Kitty Graphics Experiment").
Adopt only if every rendering/cleanup criterion passes.
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import kitty_sprite  # noqa: E402
from kitty_statusline import (  # noqa: E402
    DISPLAY_COLS, DISPLAY_ROWS, SOURCE_HEIGHT, SOURCE_WIDTH,
    delete_placement, encode_kitty_transmission, stable_numeric_id,
)

SESSION = "kitty-probe"  # fixed pseudo-session -> stable ids across runs
IMAGE_ID = stable_numeric_id(SESSION, "uma-image")
PLACEMENT_ID = stable_numeric_id(SESSION, "uma-placement")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frame", default="idle",
                        choices=["idle"] + kitty_sprite.FRAME_ORDER)
    parser.add_argument("--cols", type=int, default=DISPLAY_COLS)
    parser.add_argument("--rows", type=int, default=DISPLAY_ROWS)
    parser.add_argument("--delete", action="store_true")
    args = parser.parse_args()

    if args.delete:
        sys.stdout.write(delete_placement(IMAGE_ID, PLACEMENT_ID))
        print("[deleted image %d / placement %d]" % (IMAGE_ID, PLACEMENT_ID))
        return 0

    sys.stdout.write(encode_kitty_transmission(
        kitty_sprite.build_frame(args.frame),
        image_id=IMAGE_ID, placement_id=PLACEMENT_ID,
        source_width=SOURCE_WIDTH, source_height=SOURCE_HEIGHT,
        display_cols=max(1, args.cols), display_rows=max(1, args.rows)))
    # C=1 keeps the cursor put, so step past the image ourselves.
    sys.stdout.write("\n" * max(1, args.rows))
    print("^ %s, %dx%d cells from %dx%d px (image %d / placement %d)"
          % (args.frame, args.cols, args.rows, SOURCE_WIDTH, SOURCE_HEIGHT,
             IMAGE_ID, PLACEMENT_ID))
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
