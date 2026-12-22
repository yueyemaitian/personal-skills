#!/usr/bin/env python3
"""Read one Claude Code statusLine payload and print plain text."""

import json
import sys
from pathlib import Path

from common import parts, percentage


def account_name():
    try:
        with (Path.home() / ".claude.json").open() as stream:
            return json.load(stream).get("oauthAccount", {}).get("displayName")
    except (OSError, ValueError, AttributeError):
        return None


def render(state, user=None):
    model = (state.get("model") or {}).get("display_name")
    window = state.get("context_window") or {}
    context = window.get("used_percentage")
    if context is None:
        usage = window.get("current_usage") or {}
        keys = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
        used = sum(usage.get(key) or 0 for key in keys)
        context = percentage(used, window.get("context_window_size"))

    limits = []
    rates = state.get("rate_limits") or {}
    for key, label in (("five_hour", "5h"), ("seven_day", "7d")):
        limit = rates.get(key) or {}
        limits.append((label, limit.get("used_percentage"), limit.get("resets_at")))
    return "  ".join(parts(model, context, limits, user))


if __name__ == "__main__":
    try:
        state = json.load(sys.stdin)
    except json.JSONDecodeError:
        sys.exit(0)
    print(render(state, account_name()), end="")
