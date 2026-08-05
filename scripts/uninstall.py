#!/usr/bin/env python3
"""Remove the Uma status line from ~/.claude.

Removes only Uma-owned files and settings entries; leaves backups and all
unrelated configuration intact. Safe to run repeatedly.

Usage: python3 scripts/uninstall.py [--purge-state] [--claude-dir PATH]
"""

import argparse
import json
import os
import shutil
import sys

MARKER = "statusline-uma"
# Duplicated from uma_statusline/state.py's DEFAULT_STATE_DIR rather than
# imported: this script must keep working after the package directory has
# already been deleted (e.g. --purge-state on a half-uninstalled tree), so it
# cannot depend on importing uma_statusline. Kept in sync by hand.
DEFAULT_STATE_DIR = os.path.join(
    os.path.expanduser("~"), ".cache", "claude-code", "uma-status")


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
    parser.add_argument("--purge-state", action="store_true",
                        help="also delete session state files")
    parser.add_argument("--claude-dir",
                        default=os.path.join(os.path.expanduser("~"), ".claude"))
    args = parser.parse_args()

    claude_dir = args.claude_dir
    install_dir = os.path.join(claude_dir, MARKER)
    settings_path = os.path.join(claude_dir, "settings.json")
    removed = []

    if os.path.isdir(install_dir):
        shutil.rmtree(install_dir)
        removed.append(install_dir)

    if os.path.isfile(settings_path):
        with open(settings_path, encoding="utf-8") as fh:
            settings = json.load(fh)
        dirty = False

        status = settings.get("statusLine")
        if status and owned(status):
            del settings["statusLine"]
            dirty = True

        hooks = settings.get("hooks")
        for event in (list(hooks) if isinstance(hooks, dict) else []):
            entries = hooks[event]
            if not isinstance(entries, list):
                continue
            kept = [e for e in entries if not owned(e)]
            if kept != entries:
                hooks[event] = kept
                dirty = True
            if not hooks[event]:
                del hooks[event]
        if "hooks" in settings and not settings["hooks"]:
            del settings["hooks"]

        if dirty:
            tmp = settings_path + ".uma-tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(settings, fh, indent=2)
                fh.write("\n")
            os.replace(tmp, settings_path)
            removed.append(settings_path + " (uma entries)")

    if args.purge_state and os.path.isdir(DEFAULT_STATE_DIR):
        shutil.rmtree(DEFAULT_STATE_DIR)
        removed.append(DEFAULT_STATE_DIR)

    if removed:
        print("Removed:")
        for path in removed:
            print("  " + path)
    else:
        print("Nothing to remove.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
