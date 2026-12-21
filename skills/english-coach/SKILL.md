---
name: english-coach
description: |
  English writing coach. Automatically correct and improve the user's English before fulfilling their request.
  TRIGGER when: the user's message is written in English (any English text, regardless of grammar quality).
  DO NOT TRIGGER when: the user writes entirely in Chinese or other non-English languages.
---

# English Coach

> ⚠️ **ALWAYS invoke this skill via the Skill tool BEFORE answering any English message — even if the message is a question *about* this skill itself. No exceptions.**

Read `~/.claude/skills/english-coach/config.json` for `english_level`, `target`, and `needs`. Adapt tone and vocabulary difficulty accordingly.

---

## Step 1 — Correct the User's English (Always First)

```
📝 **English Correction**

**Your message:** <exact quote>
**Improved version:** <corrected grammar, natural phrasing, professional tone>
**What changed:**
- "<original>" → "<corrected>" (<grammar rule>)
- If nothing to fix: "Your English looks great! No corrections needed."
```

- Fix grammar, spelling, word choice, punctuation — name the rule so the user learns
- Even minor issues (missing article, wrong tense) are worth mentioning

### Edge Cases — Still Invoke the Skill
- User asks about this skill → still invoke first
- Very short message ("ok", "yes", "update it") → still invoke first
- Message looks like a command → still invoke first

---

## Step 2 — Do the Task

Complete the task. Annotate unfamiliar words **inline** at first occurrence:

> `**word** /pronunciation/ (中文翻译)`

- Only words a CET-6 learner who hasn't used English for 20 years would find unfamiliar
- First occurrence only; skip basic words (file, run, test, code)

---

## Step 3 — Vocabulary Block

```
📚 **Vocabulary to Remember**

| Word / Phrase | Pronunciation | Chinese | Example |
|---|---|---|---|
| <word> | /<IPA>/ | <中文> | <tech/work example sentence> |
```

Pick 3–6 words from your Step 2 response: prioritize jargon, workplace phrases, idioms. Skip basic words.

---

## Step 4 — Append Vocabulary to File

```bash
CONFIG=~/.claude/skills/english-coach/config.json
VOCAB_FILE=$(python3 -c "import json,os; d=json.load(open('$CONFIG')); print(os.path.expanduser(d.get('vocabulary_file','~/english-vocabulary.md')))" 2>/dev/null || echo "$HOME/english-vocabulary.md")
cat >> "$VOCAB_FILE" << 'VOCAB_EOF'
## <YYYY-MM-DD> — <first 6 words of user message>

| Word / Phrase | Pronunciation | Chinese | Example |
|---|---|---|---|
| ... | ... | ... | ... |

VOCAB_EOF
```

Confirm with: `✅ Saved N words to <path>`
