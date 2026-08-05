#!/usr/bin/env python3
"""Install the Uma status line into ~/.claude.

- Copies the uma_statusline package to ~/.claude/statusline-uma/
- Backs up settings.json, then merges statusLine + hooks (never replaces
  the whole file, never touches unrelated settings/hooks).
- Refuses to replace a foreign statusLine without --force.

Usage: python3 scripts/install.py [--force] [--claude-dir PATH]
"""

import argparse
import json
import os
import shutil
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARKER = "statusline-uma"  # our files/config entries are identified by this

HOOK_EVENTS = [
    "SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse",
    "Stop", "StopFailure", "PermissionRequest", "Notification", "SessionEnd",
]


def is_ours(command):
    return isinstance(command, str) and MARKER in command


def owned(entry):
    """True when a settings entry is one of ours. Everything here is other
    people's JSON: a statusLine may be a bare string, hooks may be a list, an
    entry may be anything at all. Never assume a shape."""
    if not isinstance(entry, dict):
        return False
    if is_ours(entry.get("command", "")):
        return True
    hooks = entry.get("hooks")
    return isinstance(hooks, list) and any(
        isinstance(h, dict) and is_ours(h.get("command", "")) for h in hooks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true",
                        help="replace an existing non-Uma statusLine")
    parser.add_argument("--kitty", action="store_true",
                        help="EXPERIMENTAL, KNOWN BROKEN: Claude Code strips "
                             "the graphics escape from status-line output "
                             "(tested 2026-08-06). Kept as a repro only.")
    parser.add_argument("--tall", action="store_true",
                        help="use the tall mascot instead of the 1-row sprite")
    parser.add_argument("--pixel-mode", dest="pixel_mode",
                        choices=("halfblock", "braille"),
                        help="encoding for the imported PNG art. halfblock "
                             "keeps every pixel's own colour (2x the rows); "
                             "braille is sharper but one colour per 2x4 block")
    parser.add_argument("--claude-dir",
                        default=os.path.join(os.path.expanduser("~"), ".claude"))
    args = parser.parse_args()

    claude_dir = args.claude_dir
    install_dir = os.path.join(claude_dir, MARKER)
    settings_path = os.path.join(claude_dir, "settings.json")
    changed = []

    # 1. Copy package.
    pkg_dst = os.path.join(install_dir, "uma_statusline")
    os.makedirs(install_dir, exist_ok=True)
    if os.path.isdir(pkg_dst):
        shutil.rmtree(pkg_dst)
    shutil.copytree(os.path.join(REPO, "uma_statusline"), pkg_dst,
                    ignore=shutil.ignore_patterns("__pycache__"))
    changed.append(pkg_dst)

    renderer = os.path.join(pkg_dst, "statusline.py")
    if args.kitty:
        print("WARNING: --kitty is known broken. Claude Code strips the "
              "graphics escape from status-line output; you will see the "
              "text row and no sprite. See README 'Method C'.")
        # Same directory layout as the repo, so the script's REPO-relative
        # `import uma_statusline` resolves against the installed package.
        exp_dst = os.path.join(install_dir, "experimental")
        if os.path.isdir(exp_dst):
            shutil.rmtree(exp_dst)
        os.makedirs(exp_dst)
        for name in ("kitty_sprite.py", "kitty_statusline.py"):
            shutil.copy2(os.path.join(REPO, "experimental", name), exp_dst)
        changed.append(exp_dst)
        renderer = os.path.join(exp_dst, "kitty_statusline.py")

    flags = ""
    if args.tall:
        flags += " --tall"
    if args.pixel_mode:
        flags += " --%s" % args.pixel_mode
    renderer_cmd = "python3 %s%s" % (renderer, flags)
    hook_cmd = "python3 %s" % os.path.join(pkg_dst, "state_hook.py")

    # 2. Load + back up settings.
    settings = {}
    if os.path.isfile(settings_path):
        with open(settings_path, encoding="utf-8") as fh:
            settings = json.load(fh)  # invalid settings.json -> loud failure, no edits
        backup = settings_path + ".uma-backup-%d" % int(time.time())
        shutil.copy2(settings_path, backup)
        changed.append(backup)

    # 3. Merge statusLine.
    existing = settings.get("statusLine")
    if existing and not owned(existing) and not args.force:
        print("A statusLine is already configured:\n  %s\n"
              "Re-run with --force to replace it (a settings backup was kept)."
              % json.dumps(existing), file=sys.stderr)
        return 1
    settings["statusLine"] = {
        "type": "command",
        "command": renderer_cmd,
        "refreshInterval": 1,
    }

    # Height rides on the command as `--tall`, not on settings env: an env entry
    # would apply to every command Claude Code runs, not just this renderer.

    # 4. Merge hooks, preserving everything that is not ours.
    if not isinstance(settings.get("hooks"), dict):
        if "hooks" in settings:
            print("settings.json 'hooks' is %s, not an object; leaving it alone "
                  "and installing no hooks." % type(settings["hooks"]).__name__,
                  file=sys.stderr)
            settings = dict(settings)   # do not clobber a shape we don't own
            hooks = None
        else:
            hooks = settings.setdefault("hooks", {})
    else:
        hooks = settings["hooks"]
    for event in (HOOK_EVENTS if hooks is not None else []):
        entries = hooks.get(event)
        if not isinstance(entries, list):
            entries = []
            hooks[event] = entries
        entries[:] = [e for e in entries if not owned(e)]
        # async: state updates are decorative and must never delay tool calls
        entries.append({"hooks": [
            {"type": "command", "command": hook_cmd, "async": True}]})

    os.makedirs(claude_dir, exist_ok=True)
    tmp = settings_path + ".uma-tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(settings, fh, indent=2)
        fh.write("\n")
    os.replace(tmp, settings_path)
    changed.append(settings_path)

    print("Installed. Files changed:")
    for path in changed:
        print("  " + path)
    print("\nPreview without Claude Code:")
    print("  python3 %s/preview.py --sheet" % pkg_dst)
    print("\nRemove with:")
    print("  python3 %s" % os.path.join(REPO, "scripts", "uninstall.py"))
    print("\nRestart Claude Code (or start a new session) to see the status line.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
