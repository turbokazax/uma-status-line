#!/usr/bin/env python3
"""Minimal statusLine probe: is the Kitty escape reaching the terminal at all?

Emits the SAME 96x64 sprite, but via file transmission (t=f) so the whole
escape is ~90 bytes instead of 32,900. If the chibi appears here but not with
kitty_statusline.py, Claude Code is truncating long status lines.
If nothing appears either way, Claude Code strips non-SGR escapes.
"""

import base64
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitty_sprite  # noqa: E402

IMAGE_ID = 7001
PLACEMENT_ID = 7001


def main():
    sys.stdin.read()
    rgba = kitty_sprite.build_frame("idle")
    path = os.path.join(tempfile.gettempdir(), "uma-probe-%d.rgba" % IMAGE_ID)
    with open(path, "wb") as fh:
        fh.write(rgba)
    encoded = base64.standard_b64encode(path.encode("utf-8")).decode("ascii")
    escape = ("\033_Ga=T,f=32,t=f,s=%d,v=%d,i=%d,p=%d,c=12,r=4,C=1,q=2;%s\033\\"
              % (kitty_sprite.W, kitty_sprite.H, IMAGE_ID, PLACEMENT_ID, encoded))
    sys.stdout.write("PROBE t=f escape=%d bytes\n%s\n \n \n \n"
                     % (len(escape), escape))
    return 0


if __name__ == "__main__":
    sys.exit(main())
