# Uma Status Line for Claude Code

A Claude Code status line with an animated terminal mascot. Row one shows the
model, working directory, Git branch and context-window usage. Below it, a
chibi horse-girl sprite stands still while you think and animates while Claude
is working.

![The Uma status line running in a terminal: an info row above an animated chibi horse-girl sprite](uma-status-line-demo.gif)

Python 3.9+, standard library only. No network calls, no third-party packages. Runs ~once per second as a subprocess, printing status rows to stdout.

## Installation

```bash
python3 scripts/install.py
```

This copies the package to `~/.claude/statusline-uma/`, backs up `~/.claude/settings.json`, and merges in:

- a `statusLine` command with `refreshInterval: 1` (drives the animation),
- async lifecycle hooks for all events (`SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PostToolUse`, `Stop`, `StopFailure`, `PermissionRequest`, `Notification`, `SessionEnd`) that track per-session working/idle state.

Unrelated settings and existing hooks are preserved. If you already have a different statusLine configured, the installer refuses; re-run with `--force` to replace it. Your settings backup is always kept.

Restart Claude Code to see the status line.

### Installation Options

```bash
python3 scripts/install.py --tall                      # tall sprite, half-block: 17 rows
python3 scripts/install.py --tall --pixel-mode braille # tall sprite, Braille: 9 rows
python3 scripts/install.py --force                    # replace an existing statusLine
python3 scripts/install.py --kitty                    # EXPERIMENTAL, known broken
python3 scripts/install.py --claude-dir /custom/path  # non-default Claude config dir
```

## Uninstall

```bash
python3 scripts/uninstall.py                # remove files + settings entries
python3 scripts/uninstall.py --purge-state  # also delete session state files
```

Only Uma-owned entries are removed; backups are left intact. Safe to run repeatedly.

## Preview without Claude Code

Render the status line and preview mascot behavior before installing:

```bash
python3 -m uma_statusline.preview --sheet                          # all states and frames
python3 -m uma_statusline.preview --watch                          # live animation
python3 -m uma_statusline.preview --state working --context 95     # custom values
python3 -m uma_statusline.preview --height tall --pixel-mode braille  # try tall sprite
python3 -m uma_statusline.preview --state idle --columns 60 --mono # narrow pane, no color
```

See `python3 -m uma_statusline.preview --help` for all options.

## Configuration

Configuration is set at install time or via environment variables.

| Setting | Method | Default | Notes |
|---------|--------|---------|-------|
| **Mascot height** | `--tall` flag at install | 1 row | `--tall` uses imported PNG art or fallback hand-authored sprite |
| **Tall sprite encoding** | `--pixel-mode` at install | `halfblock` | Choices: `halfblock` (36 cells wide, 16 rows) or `braille` (18 cells wide, 8 rows) |
| **Mascot style** | `UMA_STATUS_STYLE` env var | `braille` | Choices: `braille` (Method A, default) or `block` (Method B, half-block chars) |
| **Tall sprite mode** | `UMA_STATUS_PIXEL_MODE` env var | `halfblock` | Choices: `halfblock` or `braille` (only for `--tall` PNG art) |
| **Color** | `UMA_STATUS_NO_COLOR` or `NO_COLOR` | enabled | Set to disable ANSI colors |
| **Truecolor** | `UMA_STATUS_NO_TRUECOLOR` | auto-detect | Disable 24-bit RGB, use xterm-256 palette instead |
| **State directory** | `UMA_STATE_DIR` | `~/.cache/claude-code/uma-status` | Where session state files are stored |
| **Debug mode** | `UMA_STATUS_DEBUG` | disabled | Set to enable stderr diagnostics in the state hook (development only) |

## Rendering Methods

The project supports four rendering strategies with different visual fidelity and row count.

### Default: 1-Row Braille Sprite (Method A)

The default mascot is a **1-row Braille dot-art** sprite, 12 terminal cells wide.

- **Size**: 1 row (status area = 2 rows total: 1 info + 1 mascot)
- **Width**: 12 cells
- **Colors**: One color per 2×4 Braille block
- **Safety**: Plain text, no escape sequences beyond ANSI color codes
- **Rendering**: Authored as character matrices in `uma_statusline/frames.py`, converted to Braille at import time

Four running frames + one idle frame, animated by wall-clock time. The mascot profile shows ears, hair, ponytail, body, and alternating leg positions.

### Optional: 1-Row Half-Block Sprite (Method B)

Use `UMA_STATUS_STYLE=block` to switch from Braille to half-block Unicode characters (`▀`/`▄`/`█`).

- **Size**: 1 row (status area = 2 rows total: 1 info + 1 mascot)
- **Width**: ~8 cells (compact frame-dependent)
- **Colors**: Two independent 256-color pixels per cell (top/bottom half)
- **Safety**: Plain text, ANSI color codes only
- **Trade-off**: Lower dot resolution than Braille, but each pixel gets its own color

Same animation as Braille (idle + 4 run frames), but with per-pixel color fidelity. Implemented in `uma_statusline/block_sprite.py`.

### Optional: Tall PNG Art

Use `--tall` at install time to select a taller, more detailed sprite. The actual sprite depends on whether imported PNG art is available:

#### With Imported PNG Art (36×32 pixels)

If PNG art is available in `uma_statusline/sprite_art.py` (imported from `assets/kitasan-black/frames/` at build time), the tall sprite uses real pixel data:

**Braille mode** (`--pixel-mode braille`):
- **Size**: 8 rows (status area = 9 rows total: 1 info + 8 mascot)
- **Width**: 18 cells
- **Colors**: One color per 2×4 Braille block (dominant pixel color in each block)
- **Rendering**: `uma_statusline/pixel_sprite.py` packs 2×4 PNG pixels into Braille cells

**Half-block mode** (`--pixel-mode halfblock`, the default for `--tall`):
- **Size**: 16 rows (status area = 17 rows total: 1 info + 16 mascot)
- **Width**: 36 cells (full PNG width)
- **Colors**: Two independent 256-color RGB pixels per cell (top/bottom half-block)
- **Rendering**: Every pixel keeps its own color via half-block characters; truecolor when available, nearest xterm-256 otherwise

#### Fallback: Hand-Authored Braille (48×32 dots)

If PNG art is not available or disabled, `--tall` falls back to the hand-authored Braille sprite in `uma_statusline/tall_frames.py`:

- **Size**: 8 rows (status area = 9 rows total: 1 info + 8 mascot)
- **Width**: 24 cells
- **Colors**: One color per cell
- **Rendering**: Authored as literal character matrices; uses `scripts/sketch.py` for editing

### Rejected: Kitty Graphics (Method C)

Kitty graphics protocol was tested and **rejected** (tested 2026-08-06 in cmux with Ghostty backend, Claude Code status line, no tmux).

**Result**: Claude Code strips non-SGR ANSI escape sequences from status-line output. Only color/style codes survive. The 96×64 pixel image never appears; only the plain-text fallback renders.

**Decision**: Kitty graphics stays quarantined in `experimental/` as a reproducible failure case, never the default. Braille remains the production method.

- `experimental/kitty_sprite.py`: Builds real 96×64 RGBA chibi frames (idle + 4 run poses)
- `experimental/kitty_statusline.py`: Alternative status-line renderer using Kitty image placement; **not installed by default**

To test manually (for reproducibility only):

```bash
python3 experimental/kitty_probe.py  # 1. idle chibi, 12×4 cells
python3 experimental/kitty_probe.py  # 2. redraw replaces in place
```

See the `experimental/kitty_statusline.py` docstring and `CLAUDE.md` for the full manual test matrix. It remains experimental documentation, not a supported feature.

## How It Works

### Status Row One

Segments in order: model name, working directory, Git branch, context-window progress.

- **Model**: e.g., "Opus", "Sonnet"
- **Directory**: Home directory replaced with `~`; responsive shortening for narrow panes
- **Git branch**: "git: main" when inside a repository; omitted outside repositories. Detached HEAD shown as "detached@a1b2c3d"
- **Context bar**: 12-cell bar (configurable width) with thresholds:
  - 0–59%: normal (cyan)
  - 60–79%: warning (orange)
  - 80–89%: high (red-orange)
  - 90–100%: critical (red)

Shows `--%` until the first model response completes.

### Status Row Two

A single-row mascot (or multi-row if using `--tall`). Animated via wall-clock time; frame picked from `floor(now / 1 second) mod frame_count`.

**States**:

| State | Trigger | Appearance |
|-------|---------|-----------|
| `idle` | SessionStart, Stop, idle notification | standing still, "READY" label |
| `working` | UserPromptSubmit, Pre/PostToolUse | animated: 4-frame run cycle (1-row sprite) or the imported art's 8-step sequence, "DASH" label |
| `waiting` | PermissionRequest | standing, "WAIT" label |
| `error` | StopFailure | standing, "ERR" label |
| `unknown` | no/invalid state file | rendered as idle |

### Session State Storage

Lifecycle hooks write `~/.cache/claude-code/uma-status/<session_id_hash>.json` atomically. Each session has independent state; `SessionEnd` removes its file.

State structure:

```json
{
  "state": "working",
  "updated_at": 1720000000.0,
  "source_event": "UserPromptSubmit"
}
```

### Terminal Width Breakpoints

Responsive layout adapts row one to available columns:

| Columns | Layout |
|---------|--------|
| ≥100 | Full: `model │ cwd │ git: branch │ CTX [█░░░░░░░░░░] 52%` |
| 70–99 | Shortened: `model │ .../basename │ branch │ [█░░░░] 52%` |
| 45–69 | Compact: `model .../basename main [███░░] 52%` |
| <45 | Minimal: `model 52%` (no bar, no git) |

Mascot row indentation:

| Columns | Indent |
|---------|--------|
| ≥100 | 6 cells |
| 70–99 | 4 cells |
| <70 | 1 cell |

The tall sprite needs room for its full width, so it falls back to the 1-row
mascot below 36 columns in half-block mode and below 30 in Braille mode.

### Blank Cells

Indentation and transparent sprite areas use U+2800 (blank Braille character), not spaces. Claude Code trims leading whitespace per row, so spaces would shift the sprite left and break the layout. Braille blank is a printable no-op.

## Architecture

| Module | Purpose |
|--------|---------|
| `statusline.py` | Main renderer; reads Claude Code JSON from stdin, selects frames, builds row one, applies responsive layout, prints rows to stdout. Entry point for `statusLine.command`. |
| `state.py` | Per-session state file I/O; read/write/atomic replace; tolerates missing/broken files. |
| `state_hook.py` | Lifecycle hook script (installed as a Claude Code hook). Maps events to state transitions. Must not print to stdout (decorative only). |
| `frames.py` | Default 1-row Braille sprite; idle + 4 run frames as Braille strings; motion lines and sparkles. |
| `block_sprite.py` | Alternate 1-row half-block sprite (Method B); independent colours for top/bottom pixels. |
| `tall_frames.py` | Hand-authored 8-row Braille sprite fallback; literal character matrices for editing. |
| `pixel_sprite.py` | Renders imported PNG art in Braille or half-block encoding; handles colour quantization. |
| `sprite_art.py` | Generated file; zlib-compressed base64 PNGs from `assets/kitasan-black/frames/`. Regenerated by `scripts/import_sprite_art.py`. |
| `layout.py` | Row-one segment construction; responsive breakpoints; path shortening; context bar rendering. |
| `theme.py` | 256-color ANSI palette; bar width and thresholds; animation frame rate; labels; configuration defaults. |
| `git_info.py` | Safe Git branch lookup (timeout, no stderr spill, returns None on any failure). |
| `preview.py` | Standalone preview tool; renders status line without Claude Code; supports all frames/states/widths. |
| `braille.py` | Utility to convert binary dot matrices to Braille characters. |

### Scripts (Not Installed)

| Script | Purpose |
|--------|---------|
| `install.py` | Copies package to `~/.claude/statusline-uma/`, merges settings and hooks. |
| `uninstall.py` | Removes Uma-owned files and settings entries; optionally purges state cache. |
| `import_sprite_art.py` | Transcodes PNG files from `assets/kitasan-black/frames/` into compressed base64 in `sprite_art.py`. Run after adding new frames. |
| `png.py` | Pure-stdlib PNG decoder (zlib + struct); used by `import_sprite_art.py`. |
| `sketch.py` | Authoring tool for hand-written Braille sprites; composes dot matrices from spans, converts to Braille, emits Python literals. |

## Replacing Sprite Art

To bring your own 36×32 PNG sprites:

1. Create an 8-frame sequence (idle + 7 run poses).
2. Save as PNGs in a directory (e.g., `assets/my-art/frames/`).
3. Run the importer:
   ```bash
   python3 scripts/import_sprite_art.py assets/my-art/frames/
   ```
4. Preview at every state and frame:
   ```bash
   python3 -m uma_statusline.preview --sheet
   ```
5. Run tests:
   ```bash
   python3 -m unittest discover -s tests
   ```

**Format rules**:

- **Dimensions**: 36×32 pixels (or any even width, height divisible by 4)
- **Palette**: RGBA, RGB, greyscale, or indexed (8-bit, non-interlaced)
- **No anti-aliasing**: Pixels are either lit (alpha ≥ 128) or transparent (alpha < 128)
- **Frames**: Same 36×32 frame size for all PNGs; ordered numerically by filename

The importer deduplicates identical frames and builds `SEQUENCE` (playback order) from GIF timing. See `assets/kitasan-black/README.md` for the full pipeline.

## Tests

```bash
python3 -m unittest discover -s tests
```

Runs 181 tests covering:

- Input validation (Claude Code JSON parsing)
- Context bar edge cases (0%, near thresholds, >100%)
- Path shortening and home-directory replacement
- Git failures (mocked subprocess; no real repo required)
- State atomicity and path-traversal safety
- Hook event mapping and output silence
- Frame selection and visible width stability
- Responsive layout across 40–160 column widths
- Installer/uninstaller round-trips in temporary directories

All tests use mocks and temp files; no real Claude Code, Git, or home-directory modifications.

## Known Limitations

- East-Asian double-width characters in paths may over-count visible width (uses `len()`, not a Unicode width library)
- A terminal cell carries one foreground colour, so Braille mode shares one
  colour across each 2x4 block. Half-block mode gives every pixel its own
  colour, at half the vertical resolution and twice the rows
- Braille rendering quality depends on terminal font; visually validate at your configured cmux font size
- If a user interruption emits no `Stop` event, the mascot may remain running; enable `STALE_WORKING_SECONDS` in `theme.py` if needed (defaults to None, disabled)

## Manual cmux Validation

Automated tests cannot judge visual appearance. Validate manually in cmux:

**What to record**: cmux version, Claude Code version, OS, terminal font, font size, color mode, tmux involvement.

**Font sizes** — view `python3 -m uma_statusline.preview --sheet` at 14/15/16/17 pt: dot shape, alignment, ears visibility, run-pose distinctness, color vs monochrome.

**Behavior** — new session, before first response, prompt submit, tool use, long tool use, normal stop, interruption, permission prompt, idle notification, resume, context compaction, directory change, branch change, detached HEAD, non-git directory.

**Widths** — panes at ~40/60/80/100/120/160 columns: no wrap, no ANSI fragments, row two stays one row, no stale frames.

**Concurrency** — two Claude sessions in separate panes animating independently (working in one, idle in the other).

## Licence and artwork

The **source code** in this repository is MIT licensed — see [LICENSE](LICENSE).

The **sprite artwork** under `assets/kitasan-black/` is not. It is fan-derived
pixel art of Kitasan Black, a character from *Uma Musume: Pretty Derby*
(Cygames). It is included here so the mascot works out of the box, but it is
not covered by the MIT licence, is not owned by this project, and is not
offered for redistribution or commercial use. All rights to the underlying
character remain with their respective owners.

If you are reusing this project, swap in your own art — the renderer takes any
PNG sequence, see [Replacing Sprite Art](#replacing-sprite-art). The included
frames are a demonstration, not a dependency.

## Requirements

- Python 3.9 or later
- macOS, Linux, or other POSIX systems with a Bash shell
- Claude Code (developed and tested against 2.1.222)
- Standard library only; no external dependencies

---

**Status**: Stable. 181 automated tests passing. Manual cmux validation required before first use; visual appearance depends on terminal font and font size.
