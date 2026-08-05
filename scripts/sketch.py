#!/usr/bin/env python3
"""Authoring tool for the tall Braille sprite. Not installed, not imported by
the renderer.

Art is composed here from (start, end_exclusive) spans - far easier to get
right than hand-counting 48-character strings - then dumped as literal '#'
matrices with `--emit` for pasting into uma_statusline/frames.py. The literals
are what ships, because you can actually see the shape when editing them.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from uma_statusline.braille import matrix_to_braille

W = 48


def row(spans, cuts=()):
    cells = ["."] * W
    for a, b in spans:
        for x in range(max(0, a), min(W, b)):
            cells[x] = "#"
    for a, b in cuts:
        for x in range(max(0, a), min(W, b)):
            cells[x] = "."
    return "".join(cells)


def build(head_dx, ponytail, tail, legs, arms):
    """Shared silhouette + per-frame limbs. Keeping the head/torso identical
    across frames is what stops the run cycle looking like four characters."""
    d = head_dx
    cut = (28 + d, 29 + d)
    body = [
        row([(22 + d, 25 + d), (29 + d, 32 + d)]),                    #  0 ear tips
        row([(21 + d, 26 + d), (28 + d, 33 + d)]),                    #  1 ears
        row([(21 + d, 27 + d), (28 + d, 34 + d)]),                    #  2 ear bases
        row([(22 + d, 33 + d)]),                                      #  3 hair crown
        row([(20 + d, 35 + d)]),                                      #  4
        row([(19 + d, 36 + d)]),                                      #  5
        row([(18 + d, 37 + d)], [cut]),                               #  6 bangs edge
        row([(18 + d, 37 + d)] + ponytail[0], [cut]),                 #  7
        row([(18 + d, 37 + d)] + ponytail[1], [cut, (31 + d, 33 + d)]),  # 8 eye
        row([(18 + d, 37 + d)] + ponytail[2], [cut, (31 + d, 33 + d)]),  # 9 eye
        row([(18 + d, 38 + d)] + ponytail[3], [cut]),                 # 10 nose bump
        row([(18 + d, 36 + d)] + ponytail[4], [cut]),                 # 11
        row([(19 + d, 35 + d)] + ponytail[5], [(27 + d, 29 + d)]),    # 12 cheek
        row([(20 + d, 33 + d)] + ponytail[6], [(26 + d, 29 + d)]),    # 13 chin
        row([(22 + d, 31 + d)] + ponytail[7]),                        # 14 jaw
        row([(26, 31)] + ponytail[8]),                                # 15 neck
        row([(24, 34)] + ponytail[9] + arms[0]),                      # 16 shoulders
        row([(23, 35)] + ponytail[10] + arms[1]),                     # 17 torso
        row([(23, 34)] + arms[2]),                                    # 18
        row([(23, 33)] + arms[3]),                                    # 19
        row([(23, 33)]),                                              # 20 waist
        row([(22, 34)] + tail[0]),                                    # 21 hips
        row([(20, 36)] + tail[1]),                                    # 22 skirt flare
        row([(18, 38)] + tail[2]),                                    # 23
        row([(17, 39)] + tail[3]),                                    # 24 skirt hem
    ]
    return body + legs


def gap(spans):
    """No-op marker for readability in the frame tables below."""
    return spans


# --- idle: standing, ponytail hanging, tail down, legs together --------------
IDLE_PONY = [[(15, 21)], [(12, 19)], [(10, 17)], [(8, 15)], [(7, 13)],
             [(6, 12)], [(5, 11)], [(5, 10)], [(5, 9)], [(6, 9)], [(7, 9)]]
IDLE_TAIL = [[(14, 19)], [(12, 18)], [(11, 16)], [(10, 15)]]
IDLE_ARMS = [[], [], [], []]
IDLE_LEGS = [
    row([(9, 14), (24, 27), (30, 33)]),      # 25 tail tip, thighs
    row([(9, 13), (24, 27), (30, 33)]),      # 26
    row([(24, 27), (30, 33)]),               # 27 shins
    row([(24, 27), (30, 33)]),               # 28
    row([(23, 27), (30, 34)]),               # 29
    row([(23, 28), (30, 35)]),               # 30 boots
    row([(22, 28), (30, 36)]),               # 31
]

# --- running: ponytail streams back level, tail lifts, stride alternates -----
# Ponytail rides higher and flatter than idle - that reads as speed on its own.
RUN_PONY = [[(13, 21)], [(9, 19)], [(6, 17)], [(4, 15)], [(4, 13)],
            [(4, 12)], [(5, 11)], [(6, 10)], [(7, 10)], [(8, 10)], []]
RUN_TAIL = [[(15, 20)], [(12, 19)], [(10, 17)], [(9, 15)]]
RUN_ARMS = [[(34, 37)], [(35, 38)], [(20, 23)], [(19, 22)]]

FRAMES = {}

# A 7-phase stride cycle. Head and torso stay pixel-identical throughout; only
# legs, arms, ponytail and tail move. Ponytail/tail/arm variants cycle on a
# different period from the legs so the loop does not feel mechanical.
PONY_A = RUN_PONY
PONY_B = [[(13, 20)], [(9, 18)], [(7, 16)], [(5, 14)], [(4, 12)],
          [(4, 11)], [(5, 10)], [(6, 10)], [(7, 10)], [(8, 10)], []]
PONY_C = [[(14, 21)], [(10, 19)], [(7, 18)], [(5, 16)], [(5, 14)],
          [(5, 13)], [(6, 12)], [(7, 11)], [(8, 11)], [(9, 11)], []]
TAIL_A = RUN_TAIL
TAIL_B = [[(16, 20)], [(13, 19)], [(11, 18)], [(10, 16)]]
ARMS_A = RUN_ARMS
ARMS_B = [[(20, 23)], [(19, 22)], [(34, 37)], [(35, 38)]]

# rows 25-31 per frame: (back leg, front leg) spans
STRIDE = {
    "contact": [((23, 27), (30, 34)), ((21, 26), (32, 36)), ((19, 24), (33, 37)),
                ((18, 23), (34, 38)), ((17, 22), (34, 39)), ((16, 22), (34, 40)),
                ((15, 22), (34, 41))],
    "down":    [((24, 28), (30, 34)), ((22, 27), (31, 35)), ((20, 25), (31, 36)),
                ((19, 24), (31, 36)), ((19, 24), (31, 36)), ((20, 25), (31, 37)),
                ((21, 26), (31, 38))],
    "push":    [((24, 28), (29, 33)), ((22, 27), (30, 34)), ((19, 24), (31, 35)),
                ((17, 22), (32, 36)), ((15, 21), (32, 37)), ((14, 20), (32, 38)),
                ((13, 20), (32, 38))],
    "flight":  [((24, 28), (30, 34)), ((23, 27), (31, 35)), ((22, 26), (32, 36)),
                ((21, 26), (32, 37)), ((22, 27), (31, 36)), ((24, 29), (30, 35)),
                ((25, 30), (30, 34))],
    "strike":  [((23, 27), (30, 34)), ((22, 26), (31, 36)), ((21, 26), (33, 38)),
                ((21, 26), (34, 39)), ((22, 27), (35, 40)), ((24, 29), (35, 41)),
                ((25, 30), (35, 42))],
    "land":    [((24, 28), (30, 34)), ((23, 28), (32, 36)), ((23, 28), (33, 38)),
                ((24, 29), (34, 39)), ((25, 30), (34, 39)), ((26, 31), (34, 40)),
                ((26, 31), (34, 40))],
    "recover": [((24, 28), (30, 34)), ((24, 29), (30, 35)), ((25, 30), (30, 35)),
                ((26, 31), (30, 35)), ((26, 31), (30, 36)), ((25, 30), (30, 36)),
                ((24, 30), (30, 37))],
}

# The tail tip occupies rows 25-26 on the left; legs never reach there.
TAIL_TIP = {25: (9, 14), 26: (9, 13)}

RUN_ORDER = ["contact", "down", "push", "flight", "strike", "land", "recover"]
PONIES = [PONY_A, PONY_B, PONY_C]
TAILS = [TAIL_A, TAIL_B]
ARMS = [ARMS_A, ARMS_B]

for i, name in enumerate(RUN_ORDER):
    legs = []
    for j, (back, front) in enumerate(STRIDE[name]):
        spans = [back, front]
        tip = TAIL_TIP.get(25 + j)
        if tip:
            spans.append(tip)
        legs.append(row(spans))
    FRAMES[name] = build(2, PONIES[i % len(PONIES)], TAILS[i % len(TAILS)],
                         legs, ARMS[i % len(ARMS)])

FRAMES["idle"] = build(0, IDLE_PONY, IDLE_TAIL, IDLE_LEGS, IDLE_ARMS)

ORDER = ["idle"] + RUN_ORDER


def show(m, label):
    print("%s  %dx%d dots" % (label, len(m[0]), len(m)))
    for r in range(0, len(m), 4):
        print("   " + matrix_to_braille(m[r:r+4]))
    print()


def dump(m, label):
    print(label)
    for i, r in enumerate(m):
        print("%2d %s" % (i, r.replace(".", " ")))
    print()


def emit(m, name):
    print('    "%s": [' % name)
    for r in m:
        print('        "%s",' % r)
    print("    ],")


if __name__ == "__main__":
    for name in ORDER:
        m = FRAMES[name]
        assert len(m) == 32 and all(len(r) == W for r in m), name
        if "--emit" in sys.argv:
            emit(m, name)
        elif "--dump" in sys.argv:
            dump(m, name)
        else:
            show(m, name)
