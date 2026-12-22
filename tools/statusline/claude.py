#!/usr/bin/env python3
"""Read one Claude Code statusLine payload and print plain text.

The example sentence, if any, goes on a second line."""

import json
import re
import sys
from pathlib import Path

from common import mapping, parts, percentage


def valid_name(value):
    return (isinstance(value, str) and 0 < len(value.strip()) and len(value) <= 40
            and not re.search(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]", value))


def account_name():
    """Return the display name, or the email prefix if the name is unusable."""
    try:
        config = json.loads((Path.home() / ".claude.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    account = mapping(mapping(config).get("oauthAccount"))
    email = account.get("emailAddress")
    prefix = email.split("@")[0] if isinstance(email, str) else None
    return next((n for n in (account.get("displayName"), prefix) if valid_name(n)), None)


def render(state, user=None):
    state = mapping(state)
    model = mapping(state.get("model")).get("display_name")
    window = mapping(state.get("context_window"))
    context = window.get("used_percentage")
    if context is None:
        usage = mapping(window.get("current_usage"))
        keys = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
        used = sum(usage.get(key) or 0 for key in keys)
        context = percentage(used, window.get("context_window_size"))

    limits = []
    rates = mapping(state.get("rate_limits"))
    for key, label in (("five_hour", "5h"), ("seven_day", "7d")):
        limit = mapping(rates.get(key))
        limits.append((label, limit.get("used_percentage"), limit.get("resets_at")))
    fields, example = parts(model, context, limits, user)
    return "  ".join(fields) + (f"\n{example}" if example else "")


if __name__ == "__main__":
    try:
        state = json.loads(sys.stdin.buffer.read())
    except ValueError:
        sys.exit(0)
    sys.stdout.reconfigure(encoding="utf-8")
    print(render(state, account_name()), end="")
