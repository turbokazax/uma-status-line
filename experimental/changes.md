# Changes Required for `kitty_statusline.py`

## Purpose

Update the experimental Kitty-based Claude Code status line so it renders the new large chibi sprite correctly.

The old sprite generator produced a `48 × 16` image intended to fit approximately one terminal row. The new `kitty_sprite.py` produces genuine `96 × 64` RGBA pixel-art frames and is designed to occupy approximately:

```text
12 terminal columns × 4 terminal rows
```

The status-line renderer must therefore stop treating the mascot as a one-row image. A `96 × 64` source image displayed into one terminal row will still be vertically crushed, regardless of how detailed the source art is.

The desired layout is now conceptually:

```text
row 1: model │ directory │ Git branch │ context progress
row 2: ┐
row 3: │ 96×64 chibi sprite occupying a 12×4-cell rectangle
row 4: │
row 5: ┘
```

The implementation should preserve the existing working/idle state mechanism and Kitty transport code wherever possible, but it must change the sprite dimensions, placement dimensions, row reservation, animation handling, and cleanup behavior described below.

---

## New `kitty_sprite.py` Public API

Import the sprite module instead of duplicating its dimensions or frame names:

```python
import kitty_sprite
```

The module exposes:

```python
kitty_sprite.W              # 96 source pixels
kitty_sprite.H              # 64 source pixels
kitty_sprite.DISPLAY_COLS   # 12 terminal columns
kitty_sprite.DISPLAY_ROWS   # 4 terminal rows
kitty_sprite.FRAME_ORDER    # ["run0", "run1", "run2", "run3"]
kitty_sprite.build_frame(name)  # raw row-major RGBA bytes
```

Valid frame names are:

```text
idle
run0
run1
run2
run3
```

Do not hardcode the old values `48`, `16`, or a one-row placement anywhere in `kitty_statusline.py`.

Recommended constants in the renderer:

```python
SOURCE_WIDTH = kitty_sprite.W
SOURCE_HEIGHT = kitty_sprite.H
DISPLAY_COLS = kitty_sprite.DISPLAY_COLS
DISPLAY_ROWS = kitty_sprite.DISPLAY_ROWS
```

---

## Required Behavioral Change

### Old behavior

The old renderer likely did one or more of the following:

- Transmitted `48 × 16` raw RGBA data.
- Placed the image with `c=<width>` and `r=1`.
- Printed only one mascot line.
- Assumed the sprite occupied one terminal row.
- Cleared or replaced a one-row image.

### New behavior

The updated renderer must:

1. Generate `96 × 64` raw RGBA data.
2. Tell Kitty that the source image is 96 pixels wide and 64 pixels tall.
3. Display the image in a rectangle approximately 12 columns wide and 4 rows tall.
4. Reserve four terminal rows for the mascot inside Claude Code’s status area.
5. Replace the previous frame rather than accumulating new images.
6. Delete the placement/image cleanly when the status line exits or falls back to text.
7. Keep all four animation frames at identical source and display dimensions.

---

## Source Image Encoding

The return value of:

```python
kitty_sprite.build_frame(frame_name)
```

is raw, uncompressed, row-major RGBA data with four bytes per pixel.

The Kitty transmission metadata must therefore continue to identify the format as 32-bit RGBA.

Conceptually, the transmission must describe:

```text
format:          32-bit RGBA
source width:    96 pixels
source height:   64 pixels
payload:         base64-encoded raw RGBA bytes
```

If the current code constructs a Kitty command from values similar to `f`, `s`, and `v`, update them to use:

```python
f = 32
s = kitty_sprite.W
v = kitty_sprite.H
```

Do not send the raw RGBA bytes as though they were PNG bytes. The current `build_frame()` API returns raw pixels, not a PNG file.

If the current transport already handles chunked base64 payloads, retain that code. Large payloads should remain split into protocol-safe chunks, with the continuation flag set for all chunks except the final chunk.

---

## Kitty Display Rectangle

The target display rectangle should come from the sprite module:

```python
columns = kitty_sprite.DISPLAY_COLS  # 12
rows = kitty_sprite.DISPLAY_ROWS     # 4
```

The corresponding Kitty placement must use the equivalent of:

```text
c=12
r=4
```

Do not use:

```text
r=1
```

A 64-pixel-tall image placed into one terminal row will be reduced to roughly one cell height and the details will disappear.

The 12-by-4 rectangle is a starting point. Make the values configurable, but use `DISPLAY_COLS` and `DISPLAY_ROWS` as the defaults.

Suggested CLI or environment overrides:

```text
UMA_KITTY_COLS
UMA_KITTY_ROWS
```

Validation rules:

- Columns must be at least 1.
- Rows must be at least 1.
- Invalid overrides must fall back to the module defaults.
- The normal production default must remain `12 × 4`.

---

## Claude Code Row Reservation

This is the most important renderer change.

Drawing a Kitty image four rows tall does not necessarily cause Claude Code to reserve four status-line rows automatically. The renderer must emit enough line structure for Claude Code to treat the mascot area as four rows tall.

The complete status output should account for:

```text
1 information row
4 mascot rows
```

Therefore the renderer should produce five logical rows in total.

At minimum, emit:

```text
row 1: normal textual information
row 2: image placement begins here
row 3: reserved mascot row
row 4: reserved mascot row
row 5: reserved mascot row
```

Do not place a four-row image while returning only two logical status rows. That can cause the image to overlap Claude Code’s prompt, notifications, or other interface content.

### Direct-placement fallback

If the current implementation uses direct Kitty cursor placement rather than Unicode placeholders:

1. Print row one normally.
2. Move to or begin row two.
3. Emit the Kitty transmission/display command at the start of row two.
4. Emit the additional newlines needed to reserve the remaining mascot rows.
5. Ensure the cursor ends after the final reserved row, not inside the image rectangle.

The reserved rows may contain spaces or an invisible/reset sequence if Claude Code drops completely empty lines. Test whether empty lines are preserved. If not, output a harmless space on each reserved row.

Conceptual output shape:

```python
output = [
    info_line,
    kitty_image_escape + " ",
    " ",
    " ",
    " ",
]
print("\n".join(output))
```

The exact cursor behavior depends on the existing Kitty encoder. Do not blindly append cursor movements that conflict with the code already in place.

### Preferred placeholder placement

If the existing implementation already supports Kitty Unicode placeholders, prefer them over unmanaged direct cursor placement.

Placeholder placement is better suited to a frequently redrawn status area because the occupied cells behave more like normal terminal content. It should reduce stale-image and cursor-position problems.

When using placeholders:

- Create one image/placement for the current session.
- Reserve a `12 × 4` cell rectangle.
- Emit four rows of matching placeholders.
- Use a stable image ID and placement ID.
- Replace the transmitted image data for each animation frame.
- Do not allocate a new placement every second.

Do not attempt a placeholder rewrite unless the current Kitty helper already supports it or the protocol implementation is understood and covered by a direct cmux test.

---

## Image and Placement IDs

The renderer must not create a permanently growing sequence of Kitty images.

Use stable IDs derived from the Claude Code session ID.

Recommended approach:

```python
import hashlib


def stable_numeric_id(session_id: str, namespace: str) -> int:
    raw = f"{namespace}:{session_id}".encode("utf-8", "replace")
    value = int.from_bytes(hashlib.blake2s(raw, digest_size=4).digest(), "big")
    return max(1, value & 0x7FFFFFFF)
```

Create separate stable values for:

```text
image ID
placement ID
```

For example:

```python
image_id = stable_numeric_id(session_id, "uma-image")
placement_id = stable_numeric_id(session_id, "uma-placement")
```

Requirements:

- Different Claude sessions must not overwrite one another’s image.
- Repeated frames in the same session should reuse or replace the same logical image/placement.
- Do not use Python’s built-in `hash()` because it is randomized between processes.
- Fall back to a process-independent default identifier when no session ID is available.

---

## Animation Frame Selection

Keep the existing state distinction:

```text
idle   -> idle frame
working -> animated run frames
```

Use the new module’s frame order:

```python
if state == "working":
    frame_name = kitty_sprite.FRAME_ORDER[frame_index]
else:
    frame_name = "idle"
```

Because the status-line renderer is likely restarted for every refresh, do not rely on an in-memory frame counter.

Use time-based selection:

```python
import time

frame_duration = 1.0
frame_index = int(time.time() / frame_duration) % len(kitty_sprite.FRAME_ORDER)
```

If the renderer already receives or calculates a stable update tick, it may continue using that mechanism.

The new poses are deliberately exaggerated for a roughly one-second refresh:

```text
run0: long forward reach
run1: airborne tuck
run2: rear-leg push
run3: compact recovery stride
```

Do not rescale, crop, or pad individual frames differently. Every frame is already exactly `96 × 64` pixels.

---

## Idle, Waiting, Error, and Unknown States

The sprite module currently defines only:

```text
idle
run0
run1
run2
run3
```

Map states conservatively:

```python
if state == "working":
    # animated run frame
else:
    # idle frame
```

Until dedicated frames are added:

```text
idle   -> idle
waiting -> idle
error   -> idle
unknown -> idle
```

Do not pass unsupported names such as `waiting` or `error` to `build_frame()`. It intentionally raises `ValueError` for unknown frame names.

---

## Placement Alignment

The mascot should begin at the left edge of its image area unless the current design intentionally indents it.

If row one is much wider than the sprite, do not stretch the sprite to match row one.

Recommended layout:

```text
Opus │ ~/project │ git: main │ CTX [██████░░░░] 62%
<12-column image area>
<12-column image area>
<12-column image area>
<12-column image area>
```

Optional indentation may be applied in whole terminal columns:

```python
MASCOT_INDENT = 1
```

Any indentation must be included when calculating the available terminal width.

Do not center the image by adding pixel padding to the RGBA frame. Center it with terminal-cell spacing in the status renderer.

---

## Narrow-Terminal Behavior

The image should not force wrapping when the terminal pane is narrower than the requested display width.

Suggested behavior:

```python
available = terminal_columns - mascot_indent
```

Then choose one of the following:

1. If `available >= DISPLAY_COLS`, use the normal `12 × 4` placement.
2. If `8 <= available < DISPLAY_COLS`, reduce the displayed columns while retaining four rows.
3. If `available < 8`, disable the Kitty image and use a small text fallback.

Do not reduce the display to one row merely to make it fit. That returns to the original unreadable result.

Suggested compact fallback:

```text
ᐢ₍⸝⸝> ᴗ <⸝⸝₎ა DASH
```

or retain the existing Braille fallback if one already exists.

The fallback must still preserve the expected total number of status rows or explicitly switch to the smaller text-only layout cleanly.

---

## Cleanup and Frame Replacement

The renderer must prevent stale Kitty images.

### During animation

Prefer updating/replacing the existing image data associated with the stable session image ID.

Avoid this pattern:

```text
frame 1 -> create image ID 1001
frame 2 -> create image ID 1002
frame 3 -> create image ID 1003
...
```

Use a stable identifier or explicitly delete the previous image before showing the next frame.

### On fallback

If Kitty support becomes unavailable, the pane becomes too narrow, the sprite raises an exception, or monochrome/text mode is selected:

1. Delete the session’s existing placement/image.
2. Render the text fallback.
3. Do not leave the old chibi image onscreen.

### On session end

If the status renderer has access to session-end handling, issue a delete command for the session image and placement.

If only the state hook knows about session end, extend the cleanup hook or add a small cleanup command that uses the same stable ID derivation.

Cleanup must affect only the current session’s IDs.

---

## Error Handling

Kitty graphics are experimental and must not break the Claude Code interface.

Wrap sprite generation and protocol construction:

```python
try:
    rgba = kitty_sprite.build_frame(frame_name)
    image_output = encode_kitty_rgba(...)
except Exception as exc:
    log_debug(exc)
    image_output = text_fallback(...)
```

Requirements:

- Never print Python tracebacks into the status line.
- Keep debug output on standard error or in an opt-in log file.
- Continue printing row one even if image generation fails.
- Delete any old Kitty placement before switching to fallback text when possible.
- Validate that `len(rgba) == W * H * 4` before transmission.

Expected byte count:

```python
expected = kitty_sprite.W * kitty_sprite.H * 4  # 24576 bytes
```

---

## Suggested Renderer Structure

Refactor only as much as needed, but the following separation is recommended:

```python

def select_frame(state: str, now: float) -> str:
    ...


def build_rgba_frame(state: str, now: float) -> bytes:
    frame_name = select_frame(state, now)
    return kitty_sprite.build_frame(frame_name)


def encode_kitty_transmission(
    rgba: bytes,
    *,
    image_id: int,
    placement_id: int,
    source_width: int,
    source_height: int,
    display_cols: int,
    display_rows: int,
) -> str:
    ...


def build_status_rows(info_line: str, image_escape: str) -> list[str]:
    # Return exactly one info row plus DISPLAY_ROWS mascot rows.
    ...
```

The main function should conceptually do:

```python
context = read_claude_status_json()
state = read_session_state(context.session_id)
info_line = render_info_line(context)

frame_name = select_frame(state, time.time())
rgba = kitty_sprite.build_frame(frame_name)

image_id = stable_numeric_id(context.session_id, "uma-image")
placement_id = stable_numeric_id(context.session_id, "uma-placement")

image_escape = encode_kitty_transmission(
    rgba,
    image_id=image_id,
    placement_id=placement_id,
    source_width=kitty_sprite.W,
    source_height=kitty_sprite.H,
    display_cols=kitty_sprite.DISPLAY_COLS,
    display_rows=kitty_sprite.DISPLAY_ROWS,
)

rows = build_status_rows(info_line, image_escape)
print("\n".join(rows))
```

Adapt this to the current renderer instead of rewriting known-working JSON, Git, context-bar, and state logic unnecessarily.

---

## Configuration Changes

Add or update a Kitty-specific configuration section:

```python
KITTY_ENABLED = True
KITTY_DISPLAY_COLS = kitty_sprite.DISPLAY_COLS
KITTY_DISPLAY_ROWS = kitty_sprite.DISPLAY_ROWS
KITTY_FRAME_DURATION_SECONDS = 1.0
KITTY_MASCOT_INDENT = 0
```

Optional environment switches:

```text
UMA_KITTY=0                 disable Kitty and use text fallback
UMA_KITTY_COLS=12           override placement width
UMA_KITTY_ROWS=4            override placement height
UMA_KITTY_FRAME_SECONDS=1   override frame duration
UMA_KITTY_DEBUG=1           enable stderr/file diagnostics
```

Do not expose dozens of configuration options before the basic four-row placement is stable.

---

## Tests to Add or Update

### Unit tests

Add tests for:

1. `kitty_sprite.W == 96`.
2. `kitty_sprite.H == 64`.
3. `kitty_sprite.DISPLAY_COLS == 12`.
4. `kitty_sprite.DISPLAY_ROWS == 4`.
5. Every valid frame returns exactly `96 * 64 * 4` bytes.
6. The idle state selects `idle`.
7. The working state cycles through all names in `FRAME_ORDER`.
8. Unsupported states map to `idle` before calling `build_frame()`.
9. Stable IDs are identical across renderer processes for the same session ID.
10. Different session IDs receive different image IDs.
11. The encoded Kitty command includes the correct source width and height.
12. The encoded placement requests the correct columns and rows.
13. The status output contains one information row plus four mascot rows.
14. Narrow-terminal fallback deletes or suppresses the old placement.
15. Sprite failures do not remove row one or print a traceback.

### Manual cmux tests

Run the updated status line in cmux and verify:

- The chibi is visibly detailed rather than vertically compressed.
- The displayed image occupies about 12 columns and 4 rows.
- It does not overlap the prompt or Claude output.
- The cursor is not left inside the image area.
- The idle pose is stable.
- Working state cycles through all four running frames.
- Each frame replaces the previous frame cleanly.
- No duplicate images accumulate after several minutes.
- Resizing the pane does not leave stale graphics.
- Switching to a narrow pane activates the fallback cleanly.
- Returning to a wide pane restores the Kitty image.
- Two simultaneous Claude sessions do not overwrite each other’s mascot.
- Exiting Claude Code removes the image.
- Restarting cmux does not reveal stale placements.
- The status area still works when Claude shows a permission prompt or notification.

### Required test sizes

At minimum, test panes around:

```text
40 columns
60 columns
80 columns
100 columns
120 columns
```

Also test the actual configured cmux font at approximately:

```text
15 pt
16 pt
```

---

## Acceptance Criteria

The status-line update is complete only when all of the following are true:

1. `kitty_statusline.py` imports the new `kitty_sprite.py` API.
2. No old `48 × 16` assumptions remain.
3. The Kitty source image metadata is `96 × 64`, 32-bit RGBA.
4. The default display rectangle is `12 × 4` terminal cells.
5. The status renderer reserves four mascot rows.
6. The complete custom status area is one information row plus four mascot rows.
7. Idle state displays the `idle` frame.
8. Working state cycles through `run0`, `run1`, `run2`, and `run3`.
9. Frames replace one another rather than accumulating.
10. Multiple Claude sessions use independent stable image and placement IDs.
11. Narrow panes use a clean text/Braille fallback instead of crushing the image to one row.
12. Image failures never break the textual status information.
13. Resizing and session exit do not leave stale images.
14. The chibi remains visibly detailed in cmux at the user’s real font size.

---

## Implementation Priority

Apply changes in this order:

1. Import and use the new sprite dimensions.
2. Change Kitty placement from one row to four rows.
3. Make Claude Code reserve all four mascot rows.
4. Verify one static idle image in cmux.
5. Add stable image and placement IDs.
6. Verify clean replacement of the same image.
7. Re-enable the four working animation frames.
8. Add cleanup and fallback behavior.
9. Test resizing and concurrent sessions.
10. Only after the direct implementation is stable, consider upgrading to Kitty Unicode placeholders.

Do not debug the animation artwork before the placement is correct. The new sprite will still look bad if it is transmitted as `96 × 64` but displayed into a one-row rectangle.
