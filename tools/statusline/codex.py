"""A Codex statusline provider using newline-delimited MCP over stdio."""

import json
import os
import sys
import sqlite3
from pathlib import Path
from functools import lru_cache
from contextlib import closing

from common import mapping, parts, percentage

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


class RpcError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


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
    context = mapping(mapping(thread.get("usage")).get("context"))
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
    value = percentage(used, size)
    return round(value) if value is not None else None


def render(state):
    state = mapping(state)
    thread = mapping(state.get("thread"))
    model = mapping(thread.get("model")).get("display_name") or "Codex"
    meters = []
    limits = mapping(state.get("account")).get("rate_limits")
    limits = [r for r in limits if isinstance(r, dict)] if isinstance(limits, list) else []
    limit = next((r for r in limits if r.get("limit_id") == "codex"), limits[0] if limits else {})
    for key, minutes in [("primary_limit", 300), ("secondary_limit", 10080)]:
        w = mapping(limit.get(key))
        if w:
            duration = w.get("window_minutes") or minutes
            label = {300: "5h", 10080: "7d"}.get(duration, f"{duration}m")
            meters.append((label, w.get("used_percent"), w.get("resets_at")))
    fields, example = parts(model, context_percent(thread), meters)
    if example:
        fields.append(example)
    return {"type": "row", "props": {"gap": 2, "rowGap": 0, "wrap": "wrap"},
            "children": [{"type": "text", "children": [p]} for p in fields]}


def respond(method, params):
    if not isinstance(params, dict):
        raise RpcError(-32602, "Invalid parameters")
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
            raise RpcError(-32602, "Unknown tool name")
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
            raise RpcError(-32602, "Unknown resource URI")
        state = mapping(params.get("_meta")).get("com.openai/codex-statusline-state")
        return {
            "contents": [
                {
                    "uri": URI,
                    "mimeType": "application/json",
                    "text": json.dumps(render(state), ensure_ascii=False),
                }
            ]
        }
    raise RpcError(-32601, "Method not found")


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
                reply["result"] = respond(request["method"], request.get("params") or {})
        except json.JSONDecodeError:
            reply["error"] = {"code": -32700, "message": "Parse error"}
        except RpcError as error:
            reply["error"] = {"code": error.code, "message": str(error)}
        except Exception:
            reply["error"] = {"code": -32603, "message": "Internal error"}
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
