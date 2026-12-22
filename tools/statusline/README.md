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

## Start here on macOS or Linux

Install Git, Python 3.9 or later, and either Claude Code or Codex CLI.
If you already have this repository, open its root directory and skip the clone.

```sh
git clone https://github.com/yueyemaitian/personal-skills.git
cd personal-skills
python3 --version
```

Choose [Claude Code](#claude-code) or [Codex](#codex). Run the commands
from the repository root. Keep the checkout in place because the links
point to it. Skip links that already point to the correct scripts.
Back up existing settings before editing. Merge the examples into your
settings, preserving unrelated keys. [English Coach](#optional-english-coach)
is optional for both clients.

## Claude Code

1. Link the script.

```sh
mkdir -p ~/.claude
ln -s "$PWD/tools/statusline/claude.py" ~/.claude/statusline.sh
```

2. Create `~/.claude/settings.json` with the following JSON, or add the
`statusLine` property inside the existing top-level object. Separate it
from adjacent properties with a comma.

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

3. Test the command with sample input. Look for `ctx 50%`.

```sh
printf '%s' '{"context_window":{"used_percentage":50}}' | ~/.claude/statusline.sh
```

4. Start a new Claude Code session and send a message. Check the status
line below the prompt. See the [Claude Code status line reference](https://code.claude.com/docs/en/statusline).

## Codex

This setup uses the MCP status line provider configured locally with
Codex CLI 0.179.0. Check your version with `codex --version`. Support in
other versions is unverified. The built-in `tui.status_line` item list
alone does not register this provider.

1. Link the script and print the path to use in the next step.

```sh
mkdir -p ~/.codex
ln -s "$PWD/tools/statusline/codex.py" ~/.codex/statusline-codex.py
echo "$HOME/.codex/statusline-codex.py"
```

2. In `~/.codex/config.toml` (create it if needed), replace the example path with the absolute path
printed above. If any of these tables already exists, update its keys in place.
Do not repeat a table header. Keep any other MCP servers intact.

```toml
[tui]
status_line_provider = { server = "statusline-codex", tool = "statusline" }

[mcp_servers.statusline-codex]
command = "python3"
args = ["-u", "/absolute/path/to/.codex/statusline-codex.py"]

[mcp_servers.statusline-codex.tools.statusline]
approval_mode = "approve"
```

The last table lets Codex call the `statusline` tool without asking for
approval. Its server name must match `[mcp_servers.statusline-codex]`. If you
rename the server, rename this table and the `server` value in
`status_line_provider` too. A leftover table with the old name stops Codex
from starting with an `invalid transport` configuration error.

3. Test the script directly. The response should contain `"result": {}`.

```sh
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"ping"}' | python3 ~/.codex/statusline-codex.py
```

4. Restart Codex, send a message and check the footer for your model and
context usage. A successful ping only verifies the script. If the footer
does not change, see [Troubleshooting](#troubleshooting).

## Optional English Coach

To save new words from chat, run only the link command for your client
after creating the directories. Skip any existing skill link.

```sh
mkdir -p ~/english-coach
# Claude Code
mkdir -p ~/.claude/skills
ln -s "$PWD/skills/english-coach" ~/.claude/skills/english-coach
# Codex
mkdir -p ~/.codex/skills
ln -s "$PWD/skills/english-coach" ~/.codex/skills/english-coach
```

For automatic coaching in Codex, append [these instructions](../../config/codex/AGENTS.md)
once to `~/.codex/AGENTS.md` or the project's `AGENTS.md`. If the
workspace-write sandbox blocks vocabulary logging, run `echo "$HOME/english-coach"`
and add the printed absolute path to `~/.codex/config.toml`. Preserve any
existing entries in the list. This grants write access to that directory.

```toml
[sandbox_workspace_write]
writable_roots = ["/absolute/path/to/english-coach"]
```

The bundled defaults work without a personal config. To customize them,
see [English Coach settings](../../README.en.md#english-coach).
Start a new session and ask `Explain this project.` After the coach saves
words, check the current word from the repository root.

```sh
python3 skills/english-coach/scripts/vocab.py current
```

Send `statusline --known` by itself in chat to mark the current word as
learned. This changes the shared vocabulary for both clients.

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

## Troubleshooting

| Symptom | What to check |
|---|---|
| Link command says “File exists” | Inspect the link with `ls -l`. Keep a working link. Back up any unrelated file before replacing it. |
| Claude Code shows nothing | Run the sample input above. Check that the link target is executable and validate JSON with `python3 -m json.tool ~/.claude/settings.json`. |
| Codex cannot launch the server | Check the absolute script path. Use the output of `command -v python3` as the TOML command if Codex cannot find Python. |
| Codex rejects the provider key | Check the [Codex configuration reference](https://developers.openai.com/codex/config-reference/) for your version. Restore the previous settings if unsupported. |
| Only vocabulary is missing | Run the current-word command above. Empty output is normal when no unlearned words remain. Check file permissions and any custom vocabulary path. |

## Uninstall

1. Close the affected client. Restore the previous Claude Code `statusLine`
   property or remove it. For Codex, restore or remove only the
   `status_line_provider` key and the `[mcp_servers.statusline-codex]` and
   `[mcp_servers.statusline-codex.tools.statusline]` tables added here.
2. Inspect the links with `ls -l`. Remove only links created by this guide
   using `unlink ~/.claude/statusline.sh` or `unlink ~/.codex/statusline-codex.py`.
3. If also removing coaching, remove its skill link, coaching instructions
   and writable directory entry only if you added them. Keep
   `~/english-coach` to preserve your vocabulary and personal settings.
4. Restart the client and check that the previous footer is restored.

## Tests

From the repository root, run `python3 -m unittest discover -s tests -v`.
