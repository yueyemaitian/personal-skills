# Claude Code and Codex status lines

Both adapters use Python 3.9+ and the standard library. Keep `common.py` beside
`claude.py` and `codex.py`. The legacy names `statusline-claude.sh` and
`statusline-codex.py` are symlinks, so existing installations linked to this
checkout need no configuration changes. Restart Codex to reload its MCP process.

```text
Demo  🟢 ctx 25%  🟡 5h 65% ⟳ 14:30  🔴 7d 85% ⟳ 12-25 08:00  · Alice  · ascending /əˈsendɪŋ/ 升序的  Sort the results in ascending order.
```

Edit `common.py` to change the colors, labels or spacing within each field.
Yellow starts at 50% and red at 80%. Reset times use the local time zone.
Claude prefers the account display name, then the email prefix, then the system user.
Codex uses the system user. If Codex omits context usage, its adapter tries
the local thread database and session log. Missing data can leave the field blank.

## Vocabulary

The status line rotates through unlearned words from the English coach, each
with its example sentence as the last field. Words corrected in your own
messages alternate with the other words. When there are many corrected words,
several are shown for each other word, so each one still appears at least twice
as often. A word that has appeared more than
once also shows its count, such as `×3`, after the Chinese. A narrow window may wrap it or cut
it off. Set
`VOCAB_ROTATE_SECONDS` to change the interval from 180 seconds. All windows
share the current word, so an idle window may show an older one. Both are
hidden when no words are left or the vocabulary cannot be read. See the
[main README](../../README.en.md#vocabulary) for the commands.

## New installations on macOS or Linux

Run the relevant commands from the repository root. Skip existing links.
Merge the settings below into the corresponding files, preserving other settings.

### Claude Code

```sh
mkdir -p ~/.claude
ln -s "$PWD/tools/statusline/claude.py" ~/.claude/statusline.sh
```

In `~/.claude/settings.json`, configure the plain-text command.

```json
{
  "statusLine": {
    "type": "command",
    "command": "~/.claude/statusline.sh",
    "refreshInterval": 60
  }
}
```

`refreshInterval` is in seconds. It keeps words rotating while a session is
idle. Without it, the status line refreshes only on session activity.

Test the command with sample input.

```sh
printf '%s' '{"context_window":{"used_percentage":50}}' | ~/.claude/statusline.sh
```

### Codex

```sh
mkdir -p ~/.codex
ln -s "$PWD/tools/statusline/codex.py" ~/.codex/felix-footer.py
echo "$HOME/.codex/felix-footer.py"
```

In `~/.codex/config.toml`, replace the example path with the absolute path
printed above. Add the provider key to an existing `[tui]` table if present.

```toml
[tui]
status_line_provider = { server = "statusline-codex", tool = "statusline" }

[mcp_servers.statusline-codex]
command = "python3"
args = ["-u", "/absolute/path/to/.codex/felix-footer.py"]
```

Test the MCP connection. The response should contain `"result": {}`.

```sh
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"ping"}' | python3 ~/.codex/felix-footer.py
```

## Tests

From the repository root, run `python3 -m unittest discover -s tests -v`.
