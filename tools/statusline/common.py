"""Shared status line formatting. Reset times use the local time zone."""

import math
import os
import sys
from datetime import datetime
from pathlib import Path

COACH = Path(__file__).resolve().parents[2] / "skills" / "english-coach"


def mapping(value):
    return value if isinstance(value, dict) else {}


def is_number(value):
    return isinstance(value, (int, float)) and math.isfinite(value)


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
    if is_number(used) and is_number(size) and size > 0:
        return 100 * used / size


def vocabulary():
    """Return the current word and its example. A vocabulary problem must not hide other fields."""
    try:
        if str(COACH) not in sys.path:
            sys.path.append(str(COACH))
        import vocab
        entry = vocab.current()
        return (vocab.label(entry), vocab.example(entry)) if entry else ("", "")
    except Exception:
        return "", ""


def parts(model, context, limits, user=None):
    """Return the main fields and the example sentence, which may be empty."""
    result = [model] if model else []
    for label, value, reset in [("ctx", context, None), *limits]:
        if not is_number(value):
            continue
        n = int(value)
        dot = "🔴" if n >= 80 else "🟡" if n >= 50 else "🟢"
        text = f"{dot} {label} {n}%"
        when = reset_time(reset, label) if reset is not None else ""
        if when:
            text += " ⟳ " + when
        result.append(text)
    user = user or os.environ.get("USER") or os.environ.get("USERNAME")
    word, example = vocabulary()
    for text in (user, word):
        if text:
            result.append("· " + text)
    return result, example
