# Claude Code Uma Status Line

## Project Overview

This project implements a custom two-row status line for Claude Code running inside cmux.

The status line combines useful session information with a small animated terminal mascot inspired by the visual language of *Uma Musume: Pretty Derby*: horse ears, racing motion, energetic idol-style colors, sparkles, and a compact chibi silhouette.

The project must not copy a specific copyrighted character, sprite, costume, logo, or animation. The mascot should be an original horse-girl terminal character that evokes the general theme of horse racing and colorful anime idol aesthetics.

The final status line should look conceptually like this:

```text
Opus │ ~/dev/project │ git: feature/statusline │ CTX [██████░░░░] 62%
      ⠤⠤⠒⠂  <colored running horse-girl dot-art>  ✦ DASH
```

When Claude is idle:

```text
Opus │ ~/dev/project │ git: main │ CTX [███░░░░░░░] 31%
                 <standing horse-girl dot-art>  READY
```

The exact artwork will be developed through prototypes and tested at the user’s actual cmux font size.

---

# Primary Goals

The implementation must provide:

1. A two-row Claude Code status line.
2. Session and repository information on row one.
3. A one-row horse-girl mascot on row two.
4. One idle mascot frame.
5. Three or four running mascot frames.
6. A working-versus-idle state inferred from Claude Code lifecycle events.
7. ANSI color support.
8. Responsive layouts for different terminal widths.
9. Safe behavior outside Git repositories.
10. Independent state for simultaneous Claude Code sessions.
11. Graceful fallback when expected data is missing.
12. Straightforward installation and removal.
13. Tests for rendering, state changes, and failure cases.

---

# Desired User Experience

## Row One

Row one should display, in this order:

```text
MODEL │ WORKING DIRECTORY │ GIT BRANCH │ CONTEXT PROGRESS
```

Example:

```text
Opus │ ~/projects/storefront │ git: feature/uma-status │ CTX [██████░░░░] 61%
```

The Git segment should be omitted when the current directory is not inside a Git repository.

A detached Git state should be displayed using a short commit identifier:

```text
git: detached@a1b2c3d
```

The context bar should show current Claude context-window consumption rather than pretending to show an exact subscription quota.

Example:

```text
CTX [███████░░░░░] 58%
```

Use a configurable bar width. Twelve cells is the preferred default.

The progress bar should change color at configurable thresholds:

```text
0–59%    normal
60–79%   warning
80–89%   high
90–100%  critical
```

Do not hardcode a specific color palette into the program’s core logic. Store palette choices in a clearly isolated configuration section.

## Row Two

Row two should contain a colored horse-girl sprite that fits entirely inside one terminal row.

The sprite should:

* Be approximately 16–24 terminal cells wide.
* Use small dot-like shapes where possible.
* Be legible at a 15–16 pt terminal font.
* Have one idle frame.
* Have three or four working frames.
* Be visibly different between idle and working states.
* Avoid excessive width or visual noise.
* Remain useful in monochrome mode.
* Use motion lines, hair or tail motion, leg changes, body bounce, dust, or sparkles to communicate running.

Possible state labels:

```text
READY
DASH
RUN
THINK
WAIT
```

Labels should be optional and configurable.

The preferred initial state set is:

```text
idle
working
waiting
error
unknown
```

Only `idle` and `working` are mandatory for the first complete version.

---

# Important Constraints

## Terminal Cell Resolution

A standard terminal status line is text-cell based.

A Unicode Braille character represents a logical grid of two columns by four rows of dots. A 20-character-wide Braille sprite therefore has an approximate logical resolution of:

```text
40 dots wide × 4 dots tall
```

This is enough for a recognizable racing silhouette, but not enough for detailed anime facial features or clothing.

The artwork must therefore prioritize:

* Silhouette
* Horse ears
* Hair or ponytail shape
* Forward-leaning running posture
* Alternating leg positions
* Tail motion
* Speed lines
* Dust or sparkle particles

Do not attempt to reproduce a normal multi-row pixel-art character inside a one-row Braille canvas.

## Refresh Rate

Do not assume that Claude Code can provide smooth high-frame-rate animation.

The native status-line implementation may refresh approximately once per second. The exact behavior must be verified in the installed Claude Code version.

Design the animation so it remains understandable at roughly one frame per second.

The running effect should rely on distinct poses rather than subtle frame-to-frame changes.

## Working-State Accuracy

Claude Code may not expose a direct status-line value equivalent to:

```text
is_currently_thinking
```

The implementation should infer state using lifecycle hooks.

In this project, `working` means that the current Claude turn is active. It may include:

* Model processing
* Response generation
* Tool execution
* Waiting for a foreground tool
* Processing tool results

Do not claim that the animation exclusively represents hidden model reasoning.

## Copyright and Character Design

The mascot must be original.

It may use general ideas such as:

* Horse ears
* Ponytail
* Racing stance
* Track-and-field motion
* Idol-style sparkles
* Pink, cyan, violet, and gold colors
* Checkered-flag motifs

It must not recreate a specific *Uma Musume* character, costume, logo, pose sequence, sprite, or facial design.

---

# Candidate Rendering Methods

The project must investigate the following methods.

## Method A: Unicode Braille Dot-Art

This is the preferred first implementation.

### Advantages

* Works as normal terminal text.
* Fits naturally into Claude Code’s status-line output.
* Supports ANSI foreground colors.
* Requires no custom terminal graphics integration.
* Is fast to render.
* Is portable between terminal environments.
* Can be stored directly as strings in source code.
* Is easy to test using snapshot tests.

### Limitations

* Only four logical vertical dot positions per terminal row.
* Every illuminated dot inside one Braille cell normally shares one foreground color.
* Fine facial or costume details are impossible.
* Visual quality depends strongly on the configured terminal font.
* Braille glyphs may appear rounded, uneven, or vertically misaligned in some fonts.

### Expected Use

Create an original side-profile chibi racing silhouette.

Recommended canvas:

```text
Width: 16–24 terminal cells
Logical dot width: 32–48
Logical dot height: 4
Frames: 1 idle + 4 running
```

The implementation should allow frames to be defined as either:

1. Precomposed Unicode strings.
2. Logical dot matrices converted into Braille characters at runtime or during asset generation.

A small development utility for converting binary dot matrices into Braille strings is encouraged.

## Method B: Block and Dot Unicode Characters

Investigate characters such as:

```text
▀ ▄ █ ▌ ▐ ░ ▒ ▓ · • ⠁ ⠂
```

This method may be useful for speed lines, ground effects, labels, or sprite accents.

It is unlikely to provide a better full sprite than Braille, but it may improve some frames when combined carefully.

Do not mix unrelated glyph styles if they produce inconsistent baseline alignment.

## Method C: Kitty Graphics Protocol

cmux may support terminal graphics through its rendering engine. A real transparent bitmap could theoretically provide a much more detailed sprite.

A prototype may attempt to render a small image such as:

```text
48 × 16 pixels
```

Possible assets:

```text
idle.png
run-1.png
run-2.png
run-3.png
run-4.png
```

### Advantages

* Real per-pixel color.
* Better control over silhouette and details.
* True 15–16-pixel-tall artwork.
* Potentially smoother and more visually attractive.

### Risks

Claude Code may capture and redraw status-line command output in a way that does not preserve terminal graphics escape sequences correctly.

Potential problems include:

* Images not rendering from status-line output.
* Images appearing in the wrong terminal location.
* Old frames not being deleted.
* Images remaining after status-line redraws.
* Broken placement after terminal resizing.
* Incorrect interaction with alternate-screen mode.
* Incorrect status-line width calculations.
* Stale images remaining in scrollback.
* Different behavior when running inside tmux.

This method is experimental.

Do not use Kitty graphics as the primary implementation unless the prototype passes every required rendering and cleanup test.

## Method D: Custom Font Glyphs

A custom font could define private-use glyphs for the animation frames.

Example code points:

```text
U+E100  idle
U+E101  run frame 1
U+E102  run frame 2
U+E103  run frame 3
U+E104  run frame 4
```

A frame may require several adjacent glyphs or a font ligature to achieve adequate width.

### Advantages

* Higher vertical detail than Braille.
* Normal text behavior from Claude Code’s perspective.
* Predictable status-line width.
* Fast rendering.
* No image escape-sequence cleanup.

### Limitations

* Requires installing and configuring a custom font.
* Makes the project less portable.
* Font fallback behavior can be difficult to control.
* One foreground color normally applies per printed character.
* Glyph rasterization may blur deliberately sharp pixels.
* Multi-glyph frames may produce visible spacing.
* Font distribution and licensing add maintenance work.

This should be considered a later enhancement, not the first implementation.

---

# Recommended Development Strategy

Implement the project in this order:

1. Static row-one status information.
2. Static Braille mascot.
3. Responsive two-row layout.
4. Session state storage.
5. Lifecycle hooks.
6. Idle and running frames.
7. ANSI color regions.
8. Robust error handling.
9. Automated tests.
10. Manual cmux validation.
11. Experimental Kitty graphics prototype.
12. Optional custom-font investigation.

The primary deliverable should remain usable even if all experimental methods are rejected.

---

# Proposed Architecture

Use Python 3 unless an important platform constraint is discovered.

The core implementation should not require third-party Python packages.

Recommended files:

```text
~/.claude/
├── settings.json
├── statusline-uma/
│   ├── statusline.py
│   ├── state_hook.py
│   ├── frames.py
│   ├── theme.py
│   ├── braille.py
│   └── README.md
└── hooks/
```

Repository structure during development:

```text
claude-uma-statusline/
├── CLAUDE.md
├── README.md
├── pyproject.toml
├── src/
│   └── claude_uma_statusline/
│       ├── __init__.py
│       ├── renderer.py
│       ├── state.py
│       ├── git_info.py
│       ├── layout.py
│       ├── animation.py
│       ├── braille.py
│       ├── theme.py
│       └── cli.py
├── hooks/
│   └── state_hook.py
├── assets/
│   ├── braille/
│   └── experimental/
├── scripts/
│   ├── install.py
│   ├── uninstall.py
│   └── preview.py
└── tests/
    ├── test_renderer.py
    ├── test_layout.py
    ├── test_state.py
    ├── test_git_info.py
    ├── test_braille.py
    └── snapshots/
```

This structure may be simplified if it becomes unnecessarily complex, but renderer, state, Git, layout, and animation responsibilities should remain separated.

---

# Status-Line Renderer

The renderer should:

1. Read one JSON object from standard input.
2. Validate fields without assuming every field exists.
3. Extract model information.
4. Extract current working directory.
5. extract context-window usage.
6. Read current terminal width.
7. Query Git safely.
8. Read the state file for the current session.
9. Select an animation frame.
10. Apply responsive layout rules.
11. Print exactly two lines.
12. Exit successfully even when optional data is unavailable.

The status-line renderer must not:

* Perform network requests.
* Print debug output to standard output.
* Print Git errors.
* Block for long-running commands.
* Modify repository files.
* Assume it is running inside a Git repository.
* Assume the state file exists.
* Assume context usage is available before the first model response.

Diagnostics, when enabled, must go to standard error or an explicit log file.

---

# Input Data Handling

Treat Claude Code’s status-line JSON schema as external input.

Do not crash when fields are:

* Missing
* Null
* Empty strings
* Unexpected types
* Added in future Claude Code versions

Expected useful values may include concepts equivalent to:

```text
session identifier
model display name
current working directory
context-window size
used context percentage
remaining context percentage
```

Use the actual installed Claude Code schema as the source of truth during implementation.

Keep parsing logic isolated so schema changes do not require rewriting rendering code.

Example internal normalized structure:

```python
StatusContext(
    session_id="...",
    model_name="Opus",
    current_dir="/home/user/project",
    context_used_percent=62.0,
    terminal_columns=120,
)
```

---

# Session State System

State must be isolated per Claude Code session.

Recommended state directory:

```text
~/.cache/claude-code/uma-status/
```

Recommended file naming:

```text
<sanitized-session-id>.json
```

Example state file:

```json
{
  "state": "working",
  "updated_at": 1785966400.0,
  "source_event": "UserPromptSubmit"
}
```

Supported state values:

```text
idle
working
waiting
error
unknown
```

Write state files atomically:

1. Write to a temporary file in the same directory.
2. Flush and close it.
3. Replace the destination file atomically.

Do not allow arbitrary session identifiers to create path traversal vulnerabilities.

Sanitize identifiers or hash them before using them as filenames.

State reads must tolerate:

* Missing files
* Empty files
* Partially written files
* Invalid JSON
* Unknown state values
* Old state formats

Unknown or invalid state should fall back safely.

---

# Lifecycle Hooks

Use Claude Code lifecycle hooks to approximate whether the current turn is active.

Proposed state transitions:

| Event                                | State             |
| ------------------------------------ | ----------------- |
| Session start                        | `idle`            |
| User prompt submitted                | `working`         |
| Before tool execution                | `working`         |
| After tool execution                 | `working`         |
| Main response stopped normally       | `idle`            |
| Response stopped because of an error | `error` or `idle` |
| Permission prompt                    | `waiting`         |
| Idle prompt notification             | `idle`            |
| Session end                          | remove state file |

Hook availability and payload structure must be verified against the installed Claude Code version.

The hook program must:

* Read event JSON from standard input.
* Extract the session identifier safely.
* Update or remove the correct state file.
* Produce no normal output.
* Exit quickly.
* Avoid injecting text into Claude’s conversation.
* Log only when explicit debug mode is enabled.

A failed hook must not prevent Claude Code from functioning.

## Interrupt Handling

Some user interruptions may not produce the same stop event as a normal response completion.

Mitigations may include:

* Idle-prompt events.
* Session-start initialization.
* Stop-failure events.
* A stale-working timeout.
* An optional manual reset command.

A stale timeout must be conservative. Do not switch to idle merely because a long tool call is still running.

If implemented, make the timeout configurable and disabled by default until real behavior is observed.

---

# Animation System

## Frame Selection

The renderer is likely invoked as a new process for each status update.

Do not depend on an in-memory frame counter.

Choose the working frame using time:

```text
frame index = floor(monotonic time / frame duration) modulo frame count
```

When monotonic time cannot be shared between invocations, wall-clock time is acceptable for visual frame selection.

Default frame duration should match the practical Claude Code refresh rate.

Example:

```text
Frame 0 at second 0
Frame 1 at second 1
Frame 2 at second 2
Frame 3 at second 3
Repeat
```

The idle frame may blink occasionally, but a static first version is sufficient.

## Frame Representation

Prefer logical frame data over hardcoded colored escape-sequence strings.

Possible structure:

```python
Frame(
    segments=[
        Segment(text="⠤⠤⠒", style="motion"),
        Segment(text="⠀⣠⣶⠿⣄", style="character"),
        Segment(text="⠀✦", style="sparkle"),
    ]
)
```

This allows:

* Different colors by region.
* Monochrome fallback.
* Easier theme changes.
* Easier width measurement.
* Cleaner tests.

ANSI escape sequences must not be included when calculating visible terminal width.

## Sprite Design Requirements

The idle and running sprites should preserve a consistent overall silhouette.

Run frames should change at least two of the following:

* Front leg position
* Rear leg position
* Body height
* Head angle
* Ponytail angle
* Tail position
* Motion-line placement
* Dust position
* Sparkle position

Avoid changing the entire sprite so much that it appears to be several unrelated characters.

The animation should read correctly when viewed frame by frame.

---

# ANSI Color Handling

Use terminal-safe ANSI styling.

Preferred theme categories:

```text
model
directory
git
separator
context_normal
context_warning
context_high
context_critical
mascot_primary
mascot_secondary
motion
sparkle
idle_label
working_label
muted
error
```

Support a monochrome mode.

Disable color when:

* `NO_COLOR` is present.
* An explicit configuration option disables it.
* The environment clearly does not support ANSI color.

Do not assume that every terminal supports truecolor. A 256-color or basic-color fallback is acceptable.

Every style sequence must be reset correctly to avoid leaking color into Claude Code’s interface.

---

# Git Integration

Run Git using an argument array rather than concatenating a shell command.

Conceptual command:

```text
git -C <current-directory> symbolic-ref --short HEAD
```

Detached-head fallback:

```text
git -C <current-directory> rev-parse --short HEAD
```

Requirements:

* Use a short timeout.
* Suppress normal Git error output.
* Do not invoke an interactive shell.
* Omit the Git section outside repositories.
* Handle deleted or inaccessible directories.
* Handle worktrees.
* Handle nested repositories.
* Handle branch names containing Unicode.
* Avoid running multiple expensive Git commands unnecessarily.

A small cache may be used if Git querying causes visible delays.

Cache keys should include at least:

```text
session identifier
working directory
```

The cache must not make branch changes remain stale for an excessive time. A cache duration of approximately two seconds is a reasonable starting point.

---

# Working Directory Display

Convert the user’s home-directory prefix to:

```text
~
```

Example:

```text
/home/arnur/projects/example
```

becomes:

```text
~/projects/example
```

Responsive shortening may produce:

```text
~/projects/example
…/projects/example
…/example
example
```

Path shortening must preserve the final project directory whenever possible.

Do not calculate visible length using Python’s basic `len()` alone when Unicode width matters. Use a small internal width function or an optional dependency only when justified.

The first implementation may support common ASCII paths correctly and document complex-width limitations.

---

# Context Progress Bar

The context bar should use the normalized context percentage.

When usage is unavailable, show a neutral state such as:

```text
CTX [░░░░░░░░░░░░] --%
```

or:

```text
CTX [············] N/A
```

Do not display a fabricated zero percent unless the data genuinely indicates zero.

Bar fill calculation:

```text
filled cells = round(percent / 100 × bar width)
```

Clamp the result between zero and the bar width.

The implementation should be able to switch between these styles:

```text
[██████░░░░░░]
[######------]
[●●●●●●○○○○○○]
```

The default should favor characters that render consistently in cmux.

---

# Responsive Layout

The renderer should use terminal column width provided by Claude Code or the environment.

Do not assume that invoking `tput cols` from a captured status-line process will always return the expected value.

Suggested breakpoints:

## Wide: 100 columns or more

```text
Opus │ ~/projects/storefront │ git: feature/uma-status │ CTX [██████░░░░░░] 52%
      <full mascot animation and label>
```

## Medium: 70–99 columns

```text
Opus │ …/storefront │ feature/uma-status │ [█████░░░] 62%
    <reduced mascot animation>
```

## Narrow: 45–69 columns

```text
Opus storefront main [████░░] 67%
 <compact mascot>
```

## Very Narrow: fewer than 45 columns

```text
Opus storefront 67%
 <minimal mascot>
```

Priority order when removing information:

1. Model
2. Context percentage
3. Project directory basename
4. Context bar
5. Git branch
6. Full directory path
7. Decorative labels
8. Extra particles and motion lines

The mascot should have a compact version rather than disappearing entirely whenever practical.

---

# Performance Requirements

The renderer should normally complete fast enough that status updates do not feel delayed.

Target normal execution:

```text
Under 50 ms
```

This is a target, not a guarantee.

Requirements:

* No network calls.
* No package-manager calls.
* No repository-wide scans.
* No repeated process spawning beyond necessary Git commands.
* Short subprocess timeouts.
* Small state and cache files.
* Safe cancellation behavior.
* Graceful output when Git or state reads time out.

Measure renderer time during testing.

Do not optimize prematurely, but do not introduce obviously expensive operations into a command that may run every second.

---

# Installation

The installer should:

1. Detect the user’s Claude configuration location.
2. Create required directories.
3. Copy the renderer and hook scripts.
4. Preserve executable permissions where required.
5. Back up the existing Claude settings file.
6. Merge status-line configuration without removing unrelated settings.
7. Merge hooks without removing existing user hooks.
8. Print a concise summary of changed files.
9. Provide a preview command.
10. Provide removal instructions.

The installer must not overwrite an existing status-line configuration without either:

* Backing it up and clearly informing the user, or
* Requiring an explicit force option.

No destructive change should occur silently.

## Uninstallation

The uninstaller should:

* Remove files installed by this project.
* Remove only configuration entries owned by this project.
* Preserve unrelated Claude settings and hooks.
* Leave backups intact.
* Optionally remove session state and cache files.
* Be safe to run more than once.

---

# Preview and Development Tools

Provide a preview command that renders the status line without launching a real Claude Code session.

Example:

```bash
python -m claude_uma_statusline.preview \
  --model Opus \
  --cwd "$PWD" \
  --context 62 \
  --state working \
  --columns 100
```

The preview tool should support:

* Every animation frame.
* Idle state.
* Working state.
* Waiting state.
* Error state.
* Multiple terminal widths.
* Color and monochrome modes.
* Sample Git and non-Git states.
* Continuous animation preview.

A frame-sheet preview is useful:

```text
Idle:
<frame>

Run 1:
<frame>

Run 2:
<frame>

Run 3:
<frame>

Run 4:
<frame>
```

This allows artwork iteration without repeatedly launching Claude Code.

---

# Testing Requirements

## Automated Unit Tests

Test the following:

### Input Parsing

* Complete valid JSON.
* Missing model.
* Missing session identifier.
* Missing working directory.
* Missing context data.
* Null fields.
* Incorrect field types.
* Unknown additional fields.

### Context Bar

* Zero percent.
* Values near cell boundaries.
* Fifty percent.
* One hundred percent.
* Values below zero.
* Values above one hundred.
* Missing percentage.
* Different bar widths.

### Path Formatting

* Home-directory replacement.
* Root directory.
* Short path.
* Long path.
* Relative path.
* Unicode path.
* Inaccessible path.

### Git Information

* Normal branch.
* Detached head.
* Non-Git directory.
* Git command timeout.
* Missing Git executable.
* Deleted working directory.
* Unicode branch name.

Mock Git subprocesses in unit tests. Do not require every automated test to run inside a real repository.

### State Handling

* State creation.
* State update.
* Atomic replacement.
* State removal.
* Missing state file.
* Invalid JSON.
* Unknown state.
* Multiple session identifiers.
* Path traversal attempts.
* Concurrent writes where practical.

### Animation

* Correct frame selected at each time interval.
* Correct idle frame.
* Correct number of working frames.
* Stable visible width between frames.
* Monochrome rendering.
* ANSI reset behavior.

### Responsive Layout

Snapshot-test representative widths:

```text
40
44
45
60
69
70
80
99
100
120
160
```

Verify that visible output never exceeds the chosen width unless explicitly documented.

### Hook Behavior

* Hook prints nothing to standard output.
* Correct event-to-state mapping.
* Missing session identifier does not crash.
* Invalid hook JSON does not crash Claude Code.
* Session-end cleanup affects only the correct state file.

## Integration Tests

Where possible, test:

* Renderer receiving realistic Claude status-line JSON.
* Hook updating state followed by renderer reading it.
* Git branch changes.
* Simultaneous session state files.
* Installer merging an existing settings file.
* Uninstaller preserving unrelated settings.

Use temporary directories. Do not modify the developer’s real Claude configuration during automated tests.

---

# Manual cmux Test Plan

Automated tests cannot determine whether the art looks correct in the actual terminal.

Perform manual testing inside cmux using the real configured font.

Record:

```text
cmux version
Claude Code version
operating system
terminal font
font size
color mode
whether tmux is involved
```

## Braille Prototype Tests

Test the Braille sprite at:

```text
14 pt
15 pt
16 pt
17 pt
```

Evaluate:

* Dot shape.
* Vertical alignment.
* Character spacing.
* Whether adjacent Braille cells look continuous.
* Whether horse ears are visible.
* Whether running poses are distinguishable.
* Whether the sprite resembles a moving character rather than random noise.
* Whether colors improve or reduce clarity.
* Whether the baseline matches nearby text.

Capture screenshots of every frame.

## Status-Line Behavior Tests

Test:

* New Claude session.
* Before the first model response.
* Prompt submission.
* Normal answer generation.
* Tool use.
* Long-running tool use.
* Normal stop.
* API failure where reproducible.
* User interruption.
* Permission prompt.
* Idle notification.
* Session resume.
* Context compaction.
* Directory change.
* Branch change.
* Detached head.
* Non-Git directory.
* Terminal resize.
* Split-pane resize.
* Multiple Claude sessions in separate panes.
* Closing a session while working.
* Restarting cmux.

## Width Tests

Test panes approximately:

```text
40 columns
60 columns
80 columns
100 columns
120 columns
160 columns
```

Verify that:

* Row one remains readable.
* Row two remains exactly one row.
* No ANSI escape fragments are visible.
* No status text wraps unexpectedly.
* Old animation frames do not remain onscreen.
* Claude Code notifications remain usable.

---

# Kitty Graphics Experiment

This experiment is separate from the main implementation.

Create a minimal status-line command that attempts to display one tiny transparent bitmap through the Kitty graphics protocol.

Do not begin with full animation.

Test in this order:

1. Render a bitmap directly in a normal cmux shell.
2. Replace it using the same image identifier.
3. Delete it explicitly.
4. Render it through a minimal Claude Code status-line command.
5. Trigger repeated status-line refreshes.
6. Add normal text beside it.
7. Resize the pane.
8. Hide and redisplay the status line.
9. Switch sessions.
10. Exit Claude Code.
11. Check for stale images.
12. Repeat with and without tmux when relevant.

The experiment passes only if all of the following are true:

* The image appears in the intended status-line row.
* Text alignment remains correct.
* Each frame cleanly replaces the previous frame.
* No old image remains after redraw.
* No stale image remains after Claude exits.
* Resizing does not corrupt the display.
* Multiple panes do not interfere.
* Multiple Claude sessions do not share image identifiers.
* Status-line updates remain stable for at least several minutes.

If any of these fail, keep Kitty graphics experimental and use Braille in the production implementation.

---

# Acceptance Criteria

The primary version is complete when all of the following are true:

1. Claude Code displays exactly two custom status rows.
2. Row one shows the active model.
3. Row one shows a useful shortened working directory.
4. Row one shows the Git branch when available.
5. Row one omits Git information outside repositories.
6. Row one shows a context-window progress bar or a clear unavailable state.
7. Row two shows an original horse-girl mascot.
8. The mascot fits inside one terminal row.
9. The idle state uses a stationary frame.
10. The working state cycles through at least three distinct running frames.
11. All running frames have stable visible width.
12. The mascot remains recognizable at the user’s cmux font size.
13. ANSI colors reset correctly.
14. Monochrome mode remains readable.
15. Hooks do not print text into Claude’s conversation.
16. Multiple Claude sessions maintain independent state.
17. Invalid or missing state files do not break the renderer.
18. Git errors never appear in the status line.
19. Narrow panes receive a usable compact layout.
20. The renderer remains responsive during continuous use.
21. Installation preserves unrelated Claude settings.
22. Uninstallation removes only project-owned configuration.
23. Automated tests pass.
24. The manual cmux test matrix is documented.
25. Experimental terminal-graphics support is not enabled by default unless fully validated.

---

# Non-Goals for the First Version

Do not expand the first version into:

* A general Claude Code dashboard.
* Network usage tracking.
* Account billing or subscription analytics.
* A full terminal UI framework.
* High-frame-rate animation outside Claude Code.
* A specific copyrighted character recreation.
* Sound effects.
* Mouse interaction.
* Repository status with expensive file scans.
* A mandatory custom font.
* A mandatory Kitty graphics dependency.
* A large configuration language.

Keep the first version focused, reliable, and visually polished.

---

# Development Principles

## Prefer Reliable Terminal Behavior

A simpler Braille animation that works everywhere is better than a detailed bitmap that leaves stale images or corrupts the interface.

## Keep Experimental Work Isolated

Kitty graphics and custom-font prototypes must not complicate the default renderer.

## Test in the Actual Environment

Visual correctness depends on cmux, the selected font, font size, and Claude Code’s redraw behavior. Screenshots and manual observation are required.

## Preserve User Configuration

Never replace the entire Claude settings file. Merge changes carefully and create backups.

## Fail Quietly

The status line is decorative and informational. Failure should result in a simpler status line, not a broken Claude Code session.

## Keep Hooks Silent

Hooks must not emit normal output that could enter Claude’s context or interfere with the interface.

## Avoid Unsupported Claims

When Claude Code or cmux behavior is uncertain, build a minimal experiment and document the observed result.

---

# Initial Implementation Milestones

## Milestone 1: Static Renderer

Deliver:

* JSON input parser.
* Model segment.
* Directory segment.
* Git segment.
* Context bar.
* Two-line output.
* One static mascot.
* ANSI and monochrome modes.
* Width-aware layout.

## Milestone 2: State Hooks

Deliver:

* Session state directory.
* Atomic state writes.
* Session-specific files.
* Hook event mapping.
* Idle and working states.
* Cleanup behavior.
* Tests for hook silence.

## Milestone 3: Braille Animation

Deliver:

* One polished idle frame.
* Four polished running frames.
* Consistent frame width.
* Configurable colors.
* Time-based frame selection.
* cmux screenshots at the target font size.

## Milestone 4: Hardening

Deliver:

* Detached-head support.
* Git timeout handling.
* Missing-field handling.
* Responsive breakpoints.
* Concurrent-session tests.
* Installer and uninstaller.
* Preview utility.
* Documentation.

## Milestone 5: Experimental Rendering

Deliver:

* Minimal Kitty graphics prototype.
* Written results from the complete manual test matrix.
* A decision to reject, retain as experimental, or adopt the method.
* Optional custom-font feasibility notes.

---

# Definition of Done

The project is done when the user can install it, start Claude Code in cmux, and immediately see:

```text
model │ project directory │ optional Git branch │ context usage
original idle or running horse-girl animation
```

The horse-girl stands still while no Claude turn is active and visibly runs while Claude is working.

The interface must remain stable during normal Claude Code use, repository changes, pane resizing, interruptions, errors, simultaneous sessions, and session shutdown.

