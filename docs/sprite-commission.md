# Sprite Commission Brief (Historical Reference)

**Note**: This document describes a 48×32 pixel commission that was superceded by the imported 36×32 GIF art (`assets/kitasan-black/frames/`). It is kept as reference process documentation showing the original design requirements and animation rules. The live renderer now uses the 36×32 PNG art with Braille or half-block encoding, visible only when `--tall` is selected at install time.

---

# Sprite commission: 48 × 32 pixel horse-girl, 8 frames

Paste this whole file into another LLM. It is self-contained.

---

## What I need

Eight pieces of **48 × 32 pixel** art for an original chibi horse-girl mascot:
one idle pose plus a seven-phase run cycle.

| File | Pose |
|---|---|
| `idle.png` | standing still, weight even, legs together |
| `run1.png` | **contact** — front foot lands out in front, back leg trailing far behind |
| `run2.png` | **down** — weight settles onto the front leg, body at its lowest, back leg starting to lift |
| `run3.png` | **push** — back leg extends fully behind and drives off, front knee rising |
| `run4.png` | **flight** — airborne, both legs gathered under the body |
| `run5.png` | **strike** — opposite leg now reaches forward, legs crossing into the second half of the cycle |
| `run6.png` | **land** — that leg plants forward, trailing leg folding up |
| `run7.png` | **recover** — trailing leg tucks under the hips, ready to loop back to `run1` |

`run7` must lead naturally back into `run1` — it is a loop, not a sequence with
an end. The seven phases are a full stride: `run1`–`run4` is one leg leading,
`run5`–`run7` is the other.

## How to deliver it

**Do not try to produce the images with an image generator.** Diffusion models
cannot hit an exact 48 × 32 pixel grid with hard edges, which is the entire
requirement here. It will look approximately right and be unusable.

Instead, **write a single Python 3 script** that:

- uses only the standard library (`zlib`, `struct` — no Pillow, no numpy),
- defines each frame as a literal grid of 48 × 32 characters,
- maps characters to the palette below,
- writes the eight PNG files listed above into the current directory.

Defining the art as literal character grids in the source is the point — I need
to be able to read and hand-edit the shapes afterwards. Output the whole script
in one code block.

A minimal stdlib PNG writer, for reference:

```python
import zlib, struct

def write_png(path, width, height, get_rgba):
    raw = b"".join(
        b"\x00" + bytes(v for x in range(width) for v in get_rgba(x, y))
        for y in range(height)
    )
    def chunk(tag, data):
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw))
           + chunk(b"IEND", b""))
    open(path, "wb").write(png)
```

## Canvas rules — these are hard

1. **Exactly 48 wide × 32 tall.** Not scaled up "for visibility". Not 96 × 64.
2. **No anti-aliasing. No gradients. No shading ramps.** Every pixel is exactly
   one of the palette colours below, or fully transparent. There is no in-between
   value anywhere in the image.
3. **Transparent background** (alpha = 0). Do not fill it white.
4. Draw it as a normal 48 × 32 image with correct proportions. Do not pre-squash
   or pre-stretch it for any assumed display aspect ratio.

## Palette — use these exact RGB values, nothing else

| Region | RGB | Hex |
|---|---|---|
| Hair, horse ears, ponytail, horse tail | (247, 92, 158) | `#F75C9E` |
| Skin — face, arms, legs | (255, 218, 205) | `#FFDACD` |
| Eye | (60, 73, 128) | `#3C4980` |
| Top / torso garment | (90, 224, 238) | `#5AE0EE` |
| Skirt | (172, 117, 231) | `#AC75E7` |
| Boots | (255, 213, 76) | `#FFD54C` |

Six colours plus transparency. Do not introduce outline colours, highlights,
shadows, blush, or any seventh value — flat fills only. Regions are separated by
where one flat colour ends and the next begins.

## Character brief

An original chibi horse-girl in a track-and-field / racing register: horse ears
on top of the head, a long ponytail, a horse tail at the hips, a short flared
skirt, boots.

**She must be an original character.** Do not reproduce any specific existing
character, costume, logo, hairstyle, or pose sequence from *Uma Musume: Pretty
Derby* or any other property. General genre ideas — horse ears, ponytail, racing
stance, bright idol-adjacent colours — are fine; a recognisable specific
character is not.

**Side profile, facing right.** The ponytail and horse tail stream back to the
left and use the empty left third of the canvas.

## What actually reads at this size

32 pixels of height is roughly a face-sized thumbnail. Silhouette does nearly all
the work. Spend your pixels in this order:

1. **Horse ears** — two clear pointed shapes on top. This is the single most
   important "horse" signal.
2. **Hair silhouette** — a big distinctive mass. Chibi proportions: head roughly
   one third of total height.
3. **Ponytail** — a *thin, tapering* ribbon sweeping back and down. A thick one
   fuses with the head and the whole figure reads as one lopsided blob.
4. **Skirt flare** — a clear trapezoid. Strongest "girl" signal at this size.
5. **Thin legs** with a visible gap between them.
6. **Horse tail** at hip level, kept clearly separate from both the skirt and
   the ponytail so it doesn't merge into either.

The eye is realistically a single 2 × 2 pixel block. Do not attempt eyebrows,
mouth, nose, fingers, or costume detail — they will not survive.

Leave a 1-pixel gap between the hair mass and the face so the two read as
separate shapes rather than one silhouette.

## Animation rules

**The head and torso must be pixel-identical across all seven run frames.** Only
these may change between frames:

- front leg position
- back leg position
- arm swing
- ponytail angle
- horse tail angle

If the head or body drifts between frames, the cycle reads as seven different
characters instead of one character moving. This is the most common way this
kind of sprite fails.

The idle frame may differ more: legs together, ponytail hanging lower, tail
down, no forward lean. Idle and running should be obviously distinguishable at a
glance — the run frames should lean forward with the ponytail streaming flatter
and higher.

Frames are shown at roughly **one per second**, so poses must be strongly
distinct — a seven-frame loop takes about seven seconds. Do not try to make the
motion smooth; at this frame rate smoothness reads as a stutter. Make each of
the seven poses individually legible as a distinct moment in a stride, the way
a strip of stop-motion frames would be.

## Starting reference

This is the current idle sprite as a 48 × 32 grid — `#` is filled, `.` is empty.
It is crude and I want it replaced, but the proportions and layout work. Use it
for placement, not for quality.

```
......................###....###................
.....................#####..#####...............
.....................######.######..............
......................###########...............
....................###############.............
...................#################............
..................##########.########...........
...............#############.########...........
............################.##..####...........
..........#######.##########.##..####...........
........#######...##########.#########..........
.......######.....##########.#######............
......######.......########..######.............
.....######.........######...####...............
.....#####............#########.................
.....####.................#####.................
......###...............##########..............
.......##..............############.............
.......................###########..............
.......................##########...............
.......................##########...............
..............#####...############..............
............######..################............
...........#####..####################..........
..........#####..######################.........
.........#####..........###...###...............
.........####...........###...###...............
........................###...###...............
........................###...###...............
.......................####...####..............
.......................#####..#####.............
......................######..######............
```

Reading it top to bottom: ear tips, hair crown, hair mass with a 1-pixel gap
before the face, eye gap, ponytail sweeping down-left, jaw, shoulders, torso,
horse tail plus skirt flare, then two legs down to boots.

## Before you answer, verify

- [ ] Every frame grid is exactly 32 rows of exactly 48 characters
- [ ] Only the six palette colours appear, plus transparency
- [ ] No anti-aliased or intermediate pixel values anywhere
- [ ] Head and torso pixels are identical across run1–run7
- [ ] Both horse ears are clearly visible in every frame
- [ ] The ponytail is thin and tapering, not a wedge fused to the head
- [ ] The horse tail does not merge into the skirt
- [ ] There is a visible gap between the two legs in the idle frame
- [ ] The script uses only the standard library and writes all eight PNGs
- [ ] `run7` loops cleanly back into `run1`
- [ ] The character is original, not a specific existing character
