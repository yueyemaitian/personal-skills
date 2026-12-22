"""Shared status line formatting. Reset times use the local time zone."""

import os
from datetime import datetime


def reset_time(value, label):
    try:
        if isinstance(value, str) and not value.isdigit():
            stamp = datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone()
        else:
            stamp = datetime.fromtimestamp(int(value))
        return stamp.strftime("%H:%M" if label == "5h" else "%m-%d %H:%M")
    except (ValueError, OverflowError, OSError, TypeError):
        return ""


def percentage(used, size):
    if used is not None and size and size > 0:
        return 100 * used / size


def parts(model, context, limits, user=None):
    result = [model] if model else []
    for label, value, reset in [("ctx", context, None), *limits]:
        if value is None:
            continue
        n = int(value)
        dot = "🔴" if n >= 80 else "🟡" if n >= 50 else "🟢"
        text = f"{dot} {label} {n}%"
        when = reset_time(reset, label) if reset is not None else ""
        if when:
            text += " ↻ " + when
        result.append(text)
    user = user or os.environ.get("USER")
    if user:
        result.append("· " + user)
    return result
