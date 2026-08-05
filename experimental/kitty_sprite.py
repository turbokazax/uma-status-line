"""EXPERIMENTAL: large procedural RGBA chibi frames for Kitty graphics.

This replaces the original 48x16 one-cell-high silhouette with real pixel art.
The canvas is designed for a Kitty placement of roughly 12 columns x 4 rows
on terminals whose cells are close to an 8:16 aspect ratio.

Important: a 96x64 image only looks detailed when the caller gives it several
terminal rows. If it is forced into a single text row, the terminal must
shrink it back down and most detail will disappear.

Public API kept compatible with the previous prototype:
    W, H
    FRAME_ORDER
    build_frame(name) -> raw RGBA bytes
"""

from __future__ import annotations

from typing import Sequence

W, H = 96, 64

# Recommended Kitty placement dimensions. The display script may import these.
DISPLAY_COLS = 12
DISPLAY_ROWS = 4

# RGBA palette. All shapes are deliberately hard-edged: no antialiasing.
CLEAR = (0, 0, 0, 0)
OUTLINE = (48, 31, 67, 255)
OUTLINE_SOFT = (78, 45, 93, 255)
SKIN = (255, 218, 205, 255)
SKIN_SHADOW = (235, 171, 170, 255)
BLUSH = (255, 137, 168, 255)
WHITE = (255, 250, 255, 255)
HAIR = (247, 92, 158, 255)
HAIR_DARK = (173, 54, 124, 255)
HAIR_LIGHT = (255, 159, 199, 255)
GOLD = (255, 213, 76, 255)
GOLD_DARK = (210, 145, 43, 255)
CYAN = (90, 224, 238, 255)
CYAN_DARK = (39, 150, 180, 255)
VIOLET = (172, 117, 231, 255)
VIOLET_DARK = (103, 63, 159, 255)
NAVY = (56, 55, 119, 255)
BOOT = (85, 56, 112, 255)
EYE = (60, 73, 128, 255)
SHADOW = (80, 50, 103, 80)

# Running poses are intentionally exaggerated because Claude Code normally
# refreshes the status line only about once per second.
_POSES = {
    "idle": {
        "bob": 0,
        "lean": 0,
        "blink": False,
        "front_leg": ((57, 43), (58, 52), (61, 58)),
        "back_leg": ((49, 43), (48, 52), (46, 58)),
        "front_arm": ((60, 31), (65, 38), (64, 44)),
        "back_arm": ((48, 31), (44, 38), (46, 43)),
        "tail": 0,
        "hair": 0,
        "motion": 0,
    },
    "run0": {  # long forward reach
        "bob": -1,
        "lean": 4,
        "blink": False,
        "front_leg": ((59, 42), (68, 46), (77, 49)),
        "back_leg": ((51, 42), (43, 45), (35, 51)),
        "front_arm": ((63, 30), (69, 34), (75, 36)),
        "back_arm": ((51, 30), (44, 35), (38, 39)),
        "tail": 4,
        "hair": 5,
        "motion": 1,
    },
    "run1": {  # airborne tuck
        "bob": -4,
        "lean": 5,
        "blink": True,
        "front_leg": ((59, 39), (65, 44), (60, 50)),
        "back_leg": ((51, 39), (46, 44), (51, 49)),
        "front_arm": ((63, 27), (69, 31), (66, 36)),
        "back_arm": ((51, 27), (45, 31), (48, 36)),
        "tail": 7,
        "hair": 7,
        "motion": 2,
    },
    "run2": {  # rear-leg push
        "bob": 0,
        "lean": 3,
        "blink": False,
        "front_leg": ((58, 43), (51, 49), (45, 56)),
        "back_leg": ((50, 43), (58, 49), (67, 57)),
        "front_arm": ((62, 31), (56, 36), (50, 39)),
        "back_arm": ((50, 31), (57, 35), (64, 38)),
        "tail": 2,
        "hair": 4,
        "motion": 3,
    },
    "run3": {  # compact recovery stride
        "bob": -2,
        "lean": 2,
        "blink": False,
        "front_leg": ((57, 41), (62, 48), (57, 55)),
        "back_leg": ((49, 41), (43, 47), (37, 54)),
        "front_arm": ((61, 29), (66, 34), (62, 39)),
        "back_arm": ((49, 29), (44, 34), (48, 39)),
        "tail": 6,
        "hair": 2,
        "motion": 4,
    },
}

FRAME_ORDER = ["run0", "run1", "run2", "run3"]

Color = tuple[int, int, int, int]
Point = tuple[int, int]


def _blank() -> bytearray:
    return bytearray(CLEAR * (W * H))


def _set(px: bytearray, x: int, y: int, color: Color) -> None:
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 4
        px[i : i + 4] = bytes(color)


def _rect(px: bytearray, x0: int, y0: int, x1: int, y1: int, color: Color) -> None:
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            _set(px, x, y, color)


def _disk(px: bytearray, cx: int, cy: int, radius: int, color: Color) -> None:
    r2 = radius * radius
    for y in range(cy - radius, cy + radius + 1):
        for x in range(cx - radius, cx + radius + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r2:
                _set(px, x, y, color)


def _ellipse(
    px: bytearray,
    cx: int,
    cy: int,
    rx: int,
    ry: int,
    color: Color,
) -> None:
    if rx <= 0 or ry <= 0:
        return
    for y in range(cy - ry, cy + ry + 1):
        dy = (y - cy) / ry
        for x in range(cx - rx, cx + rx + 1):
            dx = (x - cx) / rx
            if dx * dx + dy * dy <= 1.0:
                _set(px, x, y, color)


def _polygon(px: bytearray, points: Sequence[Point], color: Color) -> None:
    """Fill a simple polygon using an integer scanline algorithm."""
    if len(points) < 3:
        return
    min_y = max(0, min(y for _, y in points))
    max_y = min(H - 1, max(y for _, y in points))
    count = len(points)
    for y in range(min_y, max_y + 1):
        intersections: list[float] = []
        for i in range(count):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % count]
            if y1 == y2:
                continue
            if y >= min(y1, y2) and y < max(y1, y2):
                t = (y - y1) / (y2 - y1)
                intersections.append(x1 + t * (x2 - x1))
        intersections.sort()
        for i in range(0, len(intersections) - 1, 2):
            x0 = int(round(intersections[i]))
            x1 = int(round(intersections[i + 1]))
            _rect(px, x0, y, x1 + 1, y + 1, color)


def _line(
    px: bytearray,
    a: Point,
    b: Point,
    color: Color,
    thickness: int = 1,
) -> None:
    """Draw a hard-edged thick line by stamping small disks along it."""
    x0, y0 = a
    x1, y1 = b
    dx = x1 - x0
    dy = y1 - y0
    steps = max(abs(dx), abs(dy), 1)
    radius = max(0, thickness // 2)
    for step in range(steps + 1):
        t = step / steps
        x = int(round(x0 + dx * t))
        y = int(round(y0 + dy * t))
        if radius:
            _disk(px, x, y, radius, color)
        else:
            _set(px, x, y, color)


def _polyline(
    px: bytearray,
    points: Sequence[Point],
    color: Color,
    thickness: int = 1,
) -> None:
    for a, b in zip(points, points[1:]):
        _line(px, a, b, color, thickness)


def _limb(
    px: bytearray,
    points: Sequence[Point],
    inner: Color,
    outer_width: int = 6,
    inner_width: int = 3,
) -> None:
    _polyline(px, points, OUTLINE, outer_width)
    _polyline(px, points, inner, inner_width)


def _star(px: bytearray, cx: int, cy: int, color: Color) -> None:
    _line(px, (cx - 3, cy), (cx + 3, cy), color, 1)
    _line(px, (cx, cy - 3), (cx, cy + 3), color, 1)
    _set(px, cx - 1, cy - 1, color)
    _set(px, cx + 1, cy + 1, color)


def _draw_motion(px: bytearray, level: int, bob: int) -> None:
    if not level:
        _ellipse(px, 53, 59, 15, 2, SHADOW)
        _star(px, 78, 18, GOLD)
        return

    # Cyan streaks are moved between frames to make the one-second animation
    # feel more alive than a simple limb swap.
    shift = (level * 3) % 8
    for x, y, length in (
        (4 + shift, 17, 16),
        (0 + shift, 25, 23),
        (8 - shift // 2, 34, 18),
        (1 + shift, 45, 14),
    ):
        _rect(px, x, y + bob, x + length, y + bob + 2, CYAN_DARK)
        _rect(px, x + 4, y + bob, x + length + 5, y + bob + 1, CYAN)

    # Dust and ground contact accents.
    dust_x = 25 + ((level * 7) % 13)
    _disk(px, dust_x, 56, 2, VIOLET)
    _disk(px, dust_x - 7, 58, 1, HAIR_LIGHT)
    _rect(px, 20, 60, 72, 61, OUTLINE_SOFT)
    _star(px, 84 - level * 2, 13 + (level % 2) * 4, GOLD)


def _draw_ponytail(px: bytearray, head_x: int, head_y: int, stretch: int) -> None:
    # Outline first, then colored interior. It streams left while running.
    outer = [
        (head_x - 9, head_y - 2),
        (head_x - 20 - stretch, head_y - 7),
        (head_x - 28 - stretch, head_y),
        (head_x - 19 - stretch, head_y + 7),
        (head_x - 7, head_y + 5),
    ]
    _polygon(px, outer, OUTLINE)
    inner = [
        (head_x - 9, head_y),
        (head_x - 19 - stretch, head_y - 4),
        (head_x - 24 - stretch, head_y),
        (head_x - 17 - stretch, head_y + 4),
        (head_x - 8, head_y + 3),
    ]
    _polygon(px, inner, HAIR_DARK)
    _line(
        px,
        (head_x - 13, head_y - 1),
        (head_x - 20 - stretch, head_y),
        HAIR_LIGHT,
        2,
    )


def _draw_tail(px: bytearray, hip_x: int, hip_y: int, lift: int) -> None:
    points = [
        (hip_x - 6, hip_y),
        (hip_x - 14, hip_y - 2 - lift // 2),
        (hip_x - 21, hip_y - lift),
        (hip_x - 27, hip_y + 2 - lift),
    ]
    _polyline(px, points, OUTLINE, 7)
    _polyline(px, points, HAIR_DARK, 4)
    _line(px, points[-2], points[-1], HAIR_LIGHT, 2)


def _draw_leg(px: bytearray, points: Sequence[Point]) -> None:
    # Stocking/leg, then a chunky boot at the last segment.
    _limb(px, points[:-1], WHITE, outer_width=7, inner_width=4)
    _line(px, points[-2], points[-1], OUTLINE, 8)
    _line(px, points[-2], points[-1], BOOT, 5)
    foot_x, foot_y = points[-1]
    direction = 1 if foot_x >= points[-2][0] else -1
    _line(px, (foot_x, foot_y), (foot_x + direction * 5, foot_y), OUTLINE, 6)
    _line(px, (foot_x, foot_y), (foot_x + direction * 4, foot_y), GOLD_DARK, 3)


def _draw_arm(px: bytearray, points: Sequence[Point]) -> None:
    _limb(px, points[:-1], VIOLET, outer_width=6, inner_width=3)
    _line(px, points[-2], points[-1], OUTLINE, 6)
    _line(px, points[-2], points[-1], SKIN, 3)
    _disk(px, points[-1][0], points[-1][1], 2, OUTLINE)
    _disk(px, points[-1][0], points[-1][1], 1, SKIN)


def _draw_body(px: bytearray, pose: dict[str, object]) -> tuple[int, int]:
    bob = int(pose["bob"])
    lean = int(pose["lean"])
    torso_x = 52 + lean
    torso_y = 31 + bob

    # Back arm first so it sits behind the torso.
    back_arm = tuple((x + lean, y + bob) for x, y in pose["back_arm"])
    _draw_arm(px, back_arm)

    # Torso outline and sailor/racing top.
    _polygon(
        px,
        [
            (torso_x - 8, torso_y - 3),
            (torso_x + 7, torso_y - 4),
            (torso_x + 10, torso_y + 11),
            (torso_x - 10, torso_y + 11),
        ],
        OUTLINE,
    )
    _polygon(
        px,
        [
            (torso_x - 6, torso_y - 1),
            (torso_x + 5, torso_y - 2),
            (torso_x + 7, torso_y + 8),
            (torso_x - 7, torso_y + 8),
        ],
        WHITE,
    )
    _polygon(
        px,
        [
            (torso_x - 5, torso_y),
            (torso_x + 5, torso_y - 1),
            (torso_x + 1, torso_y + 5),
            (torso_x - 1, torso_y + 5),
        ],
        CYAN_DARK,
    )
    _rect(px, torso_x - 1, torso_y + 2, torso_x + 2, torso_y + 9, GOLD)

    # Flared skirt gives the character a readable chibi body at small sizes.
    _polygon(
        px,
        [
            (torso_x - 8, torso_y + 7),
            (torso_x + 8, torso_y + 7),
            (torso_x + 12, torso_y + 14),
            (torso_x - 13, torso_y + 14),
        ],
        OUTLINE,
    )
    _polygon(
        px,
        [
            (torso_x - 6, torso_y + 8),
            (torso_x + 6, torso_y + 8),
            (torso_x + 9, torso_y + 12),
            (torso_x - 10, torso_y + 12),
        ],
        VIOLET,
    )
    _rect(px, torso_x - 10, torso_y + 10, torso_x + 9, torso_y + 12, HAIR_LIGHT)

    # Front arm overlays the body.
    front_arm = tuple((x + lean, y + bob) for x, y in pose["front_arm"])
    _draw_arm(px, front_arm)

    return torso_x, torso_y


def _draw_head(px: bytearray, pose: dict[str, object]) -> None:
    bob = int(pose["bob"])
    lean = int(pose["lean"])
    head_x = 55 + lean
    head_y = 18 + bob

    _draw_ponytail(px, head_x, head_y, int(pose["hair"]))

    # Hair mass and face outline.
    _ellipse(px, head_x - 2, head_y, 16, 15, OUTLINE)
    _ellipse(px, head_x - 2, head_y, 14, 13, HAIR_DARK)
    _ellipse(px, head_x + 2, head_y + 1, 11, 11, OUTLINE)
    _ellipse(px, head_x + 2, head_y + 1, 9, 9, SKIN)

    # Horse ears: outline triangles plus gold inner sections.
    left_ear = [(head_x - 11, head_y - 10), (head_x - 10, head_y - 22), (head_x - 3, head_y - 11)]
    right_ear = [(head_x + 1, head_y - 11), (head_x + 6, head_y - 22), (head_x + 10, head_y - 8)]
    _polygon(px, left_ear, OUTLINE)
    _polygon(px, right_ear, OUTLINE)
    _polygon(px, [(head_x - 9, head_y - 12), (head_x - 9, head_y - 18), (head_x - 5, head_y - 11)], GOLD)
    _polygon(px, [(head_x + 3, head_y - 12), (head_x + 6, head_y - 18), (head_x + 8, head_y - 10)], GOLD)

    # Forelock and side locks.
    _polygon(
        px,
        [
            (head_x - 8, head_y - 8),
            (head_x + 5, head_y - 10),
            (head_x + 1, head_y - 2),
            (head_x - 2, head_y - 5),
            (head_x - 5, head_y + 1),
        ],
        HAIR,
    )
    _polygon(
        px,
        [(head_x - 9, head_y - 3), (head_x - 13, head_y + 8), (head_x - 7, head_y + 6)],
        HAIR,
    )
    _rect(px, head_x - 5, head_y - 8, head_x + 1, head_y - 6, HAIR_LIGHT)

    # Ribbon at the base of the ponytail.
    _polygon(px, [(head_x - 12, head_y - 2), (head_x - 18, head_y - 7), (head_x - 17, head_y)], GOLD)
    _polygon(px, [(head_x - 12, head_y), (head_x - 18, head_y + 5), (head_x - 16, head_y - 1)], CYAN)
    _disk(px, head_x - 12, head_y - 1, 2, OUTLINE)
    _disk(px, head_x - 12, head_y - 1, 1, WHITE)

    # Face. The right-facing eye is deliberately oversized and expressive.
    if bool(pose["blink"]):
        _line(px, (head_x + 4, head_y), (head_x + 9, head_y + 1), OUTLINE, 2)
    else:
        _rect(px, head_x + 4, head_y - 3, head_x + 10, head_y + 4, OUTLINE)
        _rect(px, head_x + 5, head_y - 2, head_x + 9, head_y + 3, WHITE)
        _rect(px, head_x + 7, head_y - 1, head_x + 9, head_y + 3, EYE)
        _set(px, head_x + 8, head_y - 1, WHITE)

    _rect(px, head_x + 2, head_y + 5, head_x + 5, head_y + 7, BLUSH)
    _line(px, (head_x + 7, head_y + 6), (head_x + 10, head_y + 5), OUTLINE_SOFT, 1)


def build_frame(name: str) -> bytes:
    """Return one 96x64 frame as raw row-major RGBA bytes.

    Valid names are ``idle`` and the values in ``FRAME_ORDER``.
    ``ValueError`` is raised for unknown names so configuration mistakes are
    visible during development instead of silently producing a blank image.
    """
    try:
        pose = _POSES[name]
    except KeyError as exc:
        valid = ", ".join(_POSES)
        raise ValueError(f"unknown frame {name!r}; expected one of: {valid}") from exc

    px = _blank()
    bob = int(pose["bob"])
    lean = int(pose["lean"])

    _draw_motion(px, int(pose["motion"]), bob)

    # Back hair-tail, legs, body, and face are layered in that order.
    hip_x = 52 + lean
    hip_y = 43 + bob
    _draw_tail(px, hip_x, hip_y, int(pose["tail"]))

    back_leg = tuple((x + lean, y + bob) for x, y in pose["back_leg"])
    front_leg = tuple((x + lean, y + bob) for x, y in pose["front_leg"])
    _draw_leg(px, back_leg)
    _draw_leg(px, front_leg)

    _draw_body(px, pose)
    _draw_head(px, pose)

    return bytes(px)
