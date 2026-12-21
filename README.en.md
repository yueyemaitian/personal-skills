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
| **Trigger** | Auto-triggers when user writes in English |

A three-step English writing coach designed for learners re-entering an English-speaking workplace. User background is fully configurable per person.

**What it does:**
1. **Correct** — Rewrites the user's message with grammar fixes and explains each change
2. **Respond** — Answers the actual request with inline vocabulary annotations (pronunciation + Chinese translation)
3. **Vocabulary block** — Summarizes 3–6 key words/phrases in a table, then appends them to a persistent vocabulary log

**Config:** `skills/english-coach/config.json`
- `vocabulary_file` — path to the persistent vocabulary log (default: `~/english-vocabulary.md`)
- `user_background.english_level` — user's current English proficiency
- `user_background.target` — target workplace / context
- `user_background.needs` — focus areas for correction and annotation

---

## Tools

### statusline

| File | Deployed to | Description |
|---|---|---|
| `tools/statusline/statusline-claude.sh` | `~/.claude/statusline.sh` | Claude Code statusline provider |
| `tools/statusline/statusline-codex.py` | `~/.codex/felix-footer.py` | Codex TUI statusline provider |

---

## Project Structure

```
personal-skills/
├── skills/
│   └── english-coach/
│       ├── SKILL.md       # Skill prompt and execution logic
│       └── config.json    # Per-user configuration
└── tools/
    └── statusline/
        ├── statusline-claude.sh   # Claude Code statusline script
        └── statusline-codex.py    # Codex statusline script
```

## Deployment

```bash
# Skills
ln -s ~/develop/aispace/personal-skills/skills/english-coach ~/.claude/skills/english-coach
ln -s ~/develop/aispace/personal-skills/skills/english-coach ~/.codex/skills/english-coach

# Statusline
ln -s ~/develop/aispace/personal-skills/tools/statusline/statusline-claude.sh ~/.claude/statusline.sh
ln -s ~/develop/aispace/personal-skills/tools/statusline/statusline-codex.py ~/.codex/felix-footer.py
```
