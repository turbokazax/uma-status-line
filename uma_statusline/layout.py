"""Row-one segments and responsive layout.

Widths use len() on plain text; ANSI styling is applied by the renderer
after measurement. Complex Unicode (double-width) paths may over-count —
documented limitation for v1.
"""

import os

from . import theme


def shorten_home(path, home=None):
    home = home or os.path.expanduser("~")
    if path == home:
        return "~"
    if path.startswith(home + os.sep):
        return "~" + path[len(home):]
    return path


def _path_variants(path):
    """Progressively shorter displays, always keeping the basename."""
    variants = [path]
    parts = [p for p in path.split("/") if p]
    if len(parts) >= 2:
        variants.append("…/" + "/".join(parts[-2:]))
    if parts:
        variants.append("…/" + parts[-1])
        variants.append(parts[-1])
    else:
        variants.append("/")
    # dedupe, preserve order
    seen, out = set(), []
    for v in variants:
        if v not in seen:
            seen.add(v)
            out.append(v)
    return out


def context_bar(percent, width=None):
    """Return (bar_text, pct_text, style_name). percent may be None."""
    width = width or theme.BAR_WIDTH
    if percent is None:
        return theme.BAR_EMPTY * width, "--%", "muted"
    try:
        percent = float(percent)
    except (TypeError, ValueError):
        return theme.BAR_EMPTY * width, "--%", "muted"
    percent = max(0.0, min(100.0, percent))
    filled = max(0, min(width, round(percent / 100 * width)))
    bar = theme.BAR_FILL * filled + theme.BAR_EMPTY * (width - filled)
    return bar, "%d%%" % round(percent), theme.context_style(percent)


def visible_len(segments):
    return sum(len(text) for _, text in segments)


def _join(pieces, sep):
    """pieces: list of segment-lists. Returns one flat segment list."""
    out = []
    for i, piece in enumerate(pieces):
        if i:
            out.append(("separator", sep))
        out.extend(piece)
    return out


def build_row1(model, cwd_display, branch, percent, columns):
    """Return row-one segments fitted to `columns`."""
    model = model or "Claude"

    if columns >= 100:
        bar_w, sep, git_prefix, ctx_prefix = theme.BAR_WIDTH, " │ ", "git: ", "CTX "
        paths = _path_variants(cwd_display)
    elif columns >= 70:
        bar_w, sep, git_prefix, ctx_prefix = 8, " │ ", "", ""
        paths = _path_variants(cwd_display)[1:] or _path_variants(cwd_display)
    elif columns >= 45:
        bar_w, sep, git_prefix, ctx_prefix = 6, " ", "", ""
        paths = [_path_variants(cwd_display)[-1]]
    else:
        bar_w, sep, git_prefix, ctx_prefix = 0, " ", "", ""
        paths = [_path_variants(cwd_display)[-1]]

    bar, pct_text, ctx_style = context_bar(percent, bar_w or theme.BAR_WIDTH)
    if bar_w:
        ctx_seg = [(ctx_style, "%s[%s] %s" % (ctx_prefix, bar, pct_text))]
    else:
        ctx_seg = [(ctx_style, pct_text)]

    # Try progressively shorter paths, then drop segments per priority:
    # keep model + pct longest; drop bar, then branch, then path detail.
    for keep_bar in (True, False):
        for keep_branch in (True, False):
            for path in paths:
                pieces = [[("model", model)], [("directory", path)]]
                if branch and keep_branch:
                    pieces.append([("git", git_prefix + branch)])
                if keep_bar:
                    pieces.append(ctx_seg)
                else:
                    pieces.append([(ctx_style, pct_text)])
                row = _join(pieces, sep)
                if visible_len(row) <= columns:
                    return row

    # Last resort: model + percent, hard-truncated.
    row = [("model", model), ("separator", " "), (ctx_style, pct_text)]
    text_len = visible_len(row)
    if text_len > columns:
        row = [("model", model[: max(0, columns)])]
    return row


def row2_indent(columns):
    return 6 if columns >= 100 else 4 if columns >= 70 else 1


def build_row2(mascot_segments, columns):
    """Indent the mascot and make sure it fits the width."""
    indent = row2_indent(columns)
    # theme.BLANK, not spaces: Claude Code trims leading whitespace per row.
    row = [("", theme.BLANK * indent)] + list(mascot_segments)
    while visible_len(row) > columns and len(row) > 1:
        row.pop()  # drop label, sparkle, ... from the right
    if visible_len(row) > columns:
        row = [(row[-1][0], row[-1][1][:columns])] if columns > 0 else []
    return row
