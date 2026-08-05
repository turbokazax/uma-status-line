"""Safe git branch lookup. Never raises, never prints."""

import os
import subprocess

GIT_TIMEOUT = 0.5  # seconds per command


def _run(args, cwd):
    return subprocess.run(
        ["git", "-C", cwd] + args,
        capture_output=True,
        text=True,
        timeout=GIT_TIMEOUT,
    )


def git_branch(cwd):
    """Return branch name, 'detached@<short-sha>', or None outside a repo
    or on any failure (missing git, timeout, deleted directory...)."""
    if not cwd or not isinstance(cwd, str) or not os.path.isdir(cwd):
        return None
    try:
        result = _run(["symbolic-ref", "--short", "HEAD"], cwd)
        if result.returncode == 0:
            branch = result.stdout.strip()
            return branch or None
        result = _run(["rev-parse", "--short", "HEAD"], cwd)
        if result.returncode == 0:
            sha = result.stdout.strip()
            return "detached@" + sha if sha else None
    except Exception:
        pass
    return None
