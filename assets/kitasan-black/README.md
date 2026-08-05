# Sprite art: kitasan-black

The live mascot animation frames, imported from an 8-frame GIF loop (3 unique images with timing repeats).

This asset feeds the tall-sprite renderers in `uma_statusline/pixel_sprite.py` (Braille and half-block modes); it does not belong to Braille specifically. The same PNG frames can be rendered two ways:
- **Braille mode** (`--pixel-mode braille`): 2×4 pixels per cell → 18 cells wide, 8 rows
- **Half-block mode** (`--pixel-mode halfblock`, default): 1×2 pixels per cell → 36 cells wide, 16 rows

## Layout

```text
frames/            8 normalized 36x32 PNGs - the ones actually used
raw/               8 original 200x180 PNGs, plus raw/contact-sheet.png
contact-sheet.png  all 8 normalized frames laid out in one image, for review
```

Original frame size was 200x180. Frames were fit inside a 48x32 box
preserving aspect ratio (nearest-neighbour resize, no smoothing), landing on
36x32 for all 8 frames.

## Regenerating the baked art

The renderer must not decode PNG at startup (it runs ~once per second), so
`frames/` is baked into `uma_statusline/sprite_art.py` as zlib-compressed
base64 ahead of time:

```bash
python3 scripts/import_sprite_art.py assets/kitasan-black/frames
python3 -m uma_statusline.preview --sheet         # look at every frame
python3 -m unittest discover -s tests             # confirm nothing broke
```

`scripts/import_sprite_art.py` decodes PNGs via `scripts/png.py`
(`read_png_rgba` - pure stdlib, no Pillow), deduplicates identical frames
(GIF loops commonly repeat images to express timing), and writes `WIDTH`,
`HEIGHT`, `IMAGES`, and `SEQUENCE` into `sprite_art.py`.

## Format rules for replacement art

- A pixel is **lit** when its alpha is >= 128.
- No anti-aliasing preferred: `pixel_sprite.py` picks one dominant colour per
  Braille cell (2x4 px), so soft edges just get quantized anyway.
- Bit depth 8, not interlaced. RGBA, RGB, greyscale and indexed all decode.
- Frame width must be even and height a multiple of 4 (`pixel_sprite.available()`
  rejects geometry that doesn't pack into whole cells and the renderer falls
  back to `uma_statusline/tall_frames.py`'s hand-authored art instead).

The full commissioning brief for hand-drawn replacement art (character
design rules, palette, animation rules) is `docs/sprite-commission.md` - it
predates this imported GIF art and is kept as reference process
documentation, not as the current pipeline.

## Licence

This artwork is fan-derived pixel art of Kitasan Black, a character from
*Uma Musume: Pretty Derby* (Cygames). It is **not** covered by the project's
MIT licence, is not owned by this project, and is not offered for
redistribution or commercial use. It ships so the mascot works out of the box.

Replace it with your own frames and the whole repository is MIT-clean:

```bash
python3 scripts/import_sprite_art.py path/to/your/frames
```
