# Personal Skills

> A personal collection of Claude Code / Codex skills and tools, managed here and deployed via symlinks.

[中文版 →](README.md)

---

## Skills

### english-coach

| | |
|---|---|
| **Path** | `skills/english-coach/` |
| **Deployed (Claude Code)** | `~/.claude/skills/english-coach` → (symlink) |
| **Deployed (Codex)** | `~/.codex/skills/english-coach` → (symlink) |
| **Trigger** | Messages containing natural-language English, except bare commands and acknowledgements without mistakes, such as `commit, push` or `ok` |

A four-step English writing coach designed for learners re-entering an English-speaking workplace. User background is fully configurable per person.

**What it does:**
1. **Correct** — Rewrites the user's message with grammar fixes and explains each change
2. **Respond** — Answers the actual request with inline annotations for unfamiliar words and familiar words in a new sense (pronunciation + Chinese translation), translates conclusions, advice, and warnings into Chinese in full, and translates other key points and questions
3. **Vocabulary block** — Summarizes 3–6 key words/phrases in a table (up to 12 for long replies, plus 0–2 sentence patterns, the most useful of which is saved and counts toward the 12), putting those corrected in the user's message first, then those from conclusions and advice, then the rest of the response
4. **Save** — Saves each word once in the vocabulary file and increases its `count` when it appears again. The status lines rotate through the words you have not learned yet, with their examples, and show words corrected in your messages more often

**Optional personal settings** live in `~/english-coach/config.json`. The bundled `skills/english-coach/config.json` provides the defaults and doubles as a template. No setup is required. Personal settings override only the fields you specify. To customize settings, run these commands from the repository root and edit the home copy. Existing files are preserved. If you customized the bundled file in an earlier version, transfer your settings to the home copy before upgrading.

```sh
mkdir -p ~/english-coach
cp -n skills/english-coach/config.json ~/english-coach/config.json
```

- `vocabulary_file` — path to the vocabulary file, which must end in `.jsonl` (default: `~/english-coach/vocabulary.jsonl`)
- `user_background.english_level` — user's current English proficiency
- `user_background.target` — target workplace / context
- `user_background.needs` — focus areas for correction and annotation

---

## Tools

### statusline

| File | Deployed to | Description |
|---|---|---|
| `tools/statusline/claude.py` | `~/.claude/statusline.sh` | Claude Code statusline provider |
| `tools/statusline/codex.py` | `~/.codex/statusline-codex.py` | Codex TUI statusline provider |

[Claude Code setup](tools/statusline/README.md#claude-code) · [Codex setup](tools/statusline/README.md#codex) · [Optional English Coach](tools/statusline/README.md#optional-english-coach)

---

## Project Structure

```
personal-skills/
├── config/
│   └── codex/AGENTS.md
├── skills/
│   └── english-coach/
│       ├── SKILL.md       # Skill prompt and execution logic
│       ├── config.json    # Defaults and template
│       └── scripts/
│           └── vocab.py   # Vocabulary file and rotation
└── tools/
    └── statusline/
        ├── common.py
        ├── claude.py
        ├── codex.py
        └── README.md
```

## Deployment

### English coaching

Requires Python 3.9 or later. Run these commands from the repository root. Create links only for the clients you use, and skip links that already exist.

```bash
mkdir -p ~/.claude/skills ~/.codex/skills ~/english-coach
ln -s "$PWD/skills/english-coach" ~/.claude/skills/english-coach
ln -s "$PWD/skills/english-coach" ~/.codex/skills/english-coach
```

#### Vocabulary

Send `statusline --known` by itself in Codex or Claude Code to ask english-coach to mark the displayed word as learned. Sessions using the same vocabulary file share the rotation. If the client misses the shortcut, run the `known` command below from the repository root without a word argument.

| Command | Purpose |
|---|---|
| `python3 skills/english-coach/scripts/vocab.py known [word]` | Mark a word, by default the current one, as learned |
| `python3 skills/english-coach/scripts/vocab.py unknown <word>` | Undo that mark |
| `python3 skills/english-coach/scripts/vocab.py next` / `prev` | Switch words |
| `python3 skills/english-coach/scripts/vocab.py migrate [file]` | Import the old Markdown tables and keep the original file |

By default, `migrate` reads `english-vocabulary.md` beside the vocabulary file.

#### Codex

If Codex runs in the `workspace-write` sandbox, add the absolute path of `~/english-coach` to `writable_roots` under `[sandbox_workspace_write]` in `~/.codex/config.toml`. Otherwise it cannot save words.

For coaching on every English message, append [the coaching instructions](config/codex/AGENTS.md) once to `~/.codex/AGENTS.md`. To enable coaching for one project only, use `AGENTS.md` in that project's root instead.

Start a new session and try `Explain this project.` Check that the correction appears before the answer.

### Statusline

Both clients share Python formatting in `common.py` and need only Python 3.9 or later, not jq. Existing symlinks still work. Restart Codex to reload the provider. See the [setup and testing guide](tools/statusline/README.md).
