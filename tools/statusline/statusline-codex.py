"""A Codex statusline provider using newline-delimited MCP over stdio."""

import json
import os
import sys
import sqlite3
from pathlib import Path
from functools import lru_cache
from contextlib import closing

# Codex home directory — set via CODEX_HOME env var injected by Codex itself,
# or falls back to the conventional ~/.codex location.
CODEX_HOME = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))

URI = "ui://statusline-codex/footer"
TOOL = {
    "name": "statusline",
    "title": "Codex statusline",
    "description": "Show the current model, context and usage limits in the Codex footer.",
    "inputSchema": {"type": "object", "properties": {}},
    "_meta": {
        "openai/ui": {"entrypoints": [{"type": "statusline", "resourceUri": URI}]}
    },
}

from datetime import datetime


def meter(label, value, reset=None):
    n = int(value)
    dot = "🔴" if n >= 80 else "🟡" if n >= 50 else "🟢"
    text = f"{dot} {label} {n}%"
    if reset:
        fmt = "%H:%M" if label == "5h" else "%m-%d %H:%M"
        text += " ↻ " + datetime.fromtimestamp(reset).strftime(fmt)
    return text


@lru_cache(maxsize=16)
def session_path(thread_id):
    db = CODEX_HOME / "state_5.sqlite"
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True, timeout=0.05)) as conn:
        row = conn.execute("SELECT rollout_path FROM threads WHERE id=?", (thread_id,)).fetchone()
    if not row:
        raise LookupError
    return Path(row[0])


@lru_cache(maxsize=16)
def recent_usage(path, mtime):
    # Bound disk reads even for long threads.
    with path.open("rb") as stream:
        stream.seek(max(0, stream.seek(0, 2) - 512 * 1024))
        lines = stream.read().splitlines()
    for line in reversed(lines):
        if b'"token_count"' not in line:
            continue
        try:
            event = json.loads(line).get("payload") or {}
        except ValueError:
            continue
        if event.get("type") == "token_count" and event.get("info"):
            info = event["info"]
            return info["last_token_usage"]["total_tokens"], info.get("model_context_window")
    return None, None


def context_percent(thread):
    context = thread.get("usage", {}).get("context") or {}
    if context.get("used_percentage") is not None:
        return context["used_percentage"]
    used = context.get("used_tokens")
    size = context.get("context_window_size")
    if (used is None or not size) and thread.get("id"):
        try:
            path = session_path(thread["id"])
            last, window = recent_usage(path, path.stat().st_mtime_ns)
            used = last if used is None else used
            size = size or window
        except (OSError, sqlite3.Error, LookupError, ValueError, TypeError, AttributeError):
            pass
    if used is not None and size and size > 0:
        return round(100 * used / size)


def render(state):
    thread = state.get("thread", {})
    parts = [thread.get("model", {}).get("display_name") or "Codex"]
    ctx = context_percent(thread)
    if ctx is not None:
        parts.append(meter("ctx", ctx))
    limits = state.get("account", {}).get("rate_limits", [])
    limit = next((r for r in limits if r["limit_id"] == "codex"), limits[0] if limits else {})
    for key, minutes in [("primary_limit", 300), ("secondary_limit", 10080)]:
        w = limit.get(key)
        if w:
            duration = w.get("window_minutes") or minutes
            label = {300: "5h", 10080: "7d"}.get(duration, f"{duration}m")
            parts.append(meter(label, w["used_percent"], w.get("resets_at")))
    parts.append("· " + os.environ.get("USER", ""))
    return {"type": "row", "props": {"gap": 2, "rowGap": 0, "wrap": "wrap"},
            "children": [{"type": "text", "children": [p]} for p in parts]}


def respond(method, params):
    if method == "initialize":
        return {
            "protocolVersion": "2025-06-18",
            "capabilities": {"tools": {}, "resources": {}},
            "serverInfo": {"name": "statusline-codex", "version": "1.0"},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call":
        if params.get("name") != TOOL["name"]:
            raise ValueError("Unknown tool name")
        return {
            "content": [{"type": "text", "text": f"The statusline resource is {URI}."}]
        }
    if method == "resources/list":
        return {
            "resources": [
                {"name": "footer", "uri": URI, "mimeType": "application/json"}
            ]
        }
    if method == "resources/templates/list":
        return {"resourceTemplates": []}
    if method == "resources/read":
        if params.get("uri") != URI:
            raise ValueError("Unknown resource URI")
        state = params.get("_meta", {}).get("com.openai/codex-statusline-state", {})
        return {
            "contents": [
                {
                    "uri": URI,
                    "mimeType": "application/json",
                    "text": json.dumps(render(state), ensure_ascii=False),
                }
            ]
        }
    raise KeyError(method)


def main():
    for line in sys.stdin.buffer:
        reply = {"jsonrpc": "2.0", "id": None}
        try:
            request = json.loads(line)
            if not isinstance(request, dict) or not isinstance(
                    request.get("method"), str
            ):
                reply["error"] = {"code": -32600, "message": "Invalid request"}
            elif "id" not in request:
                continue
            else:
                reply["id"] = request["id"]
                reply["result"] = respond(request["method"], request.get("params", {}))
        except json.JSONDecodeError:
            reply["error"] = {"code": -32700, "message": "Parse error"}
        except KeyError:
            reply["error"] = {"code": -32601, "message": "Method not found"}
        except (TypeError, ValueError, AttributeError):
            reply["error"] = {"code": -32602, "message": "Invalid parameters"}
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
