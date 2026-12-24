---
name: english-coach
description: |
  English writing coach. Automatically correct and improve the user's English before fulfilling their request.
  TRIGGER when: the user's message is written in English (any English text, regardless of grammar quality), except a bare command or acknowledgement.
  SKIP bare commands and acknowledgements with no language mistake worth correcting: "commit, push", "ok", "yes", "run tests", "fix the bug and push it". Still TRIGGER for short messages with mistakes ("how to undo last commit?", "please check this codes"), and when unsure.
  TRIGGER also for the exact command "statusline --known" or requests in any language to mark the current status bar word as learned (e.g. 将状态栏当前单词标记为已记住).
  For other requests, DO NOT TRIGGER when: the user writes entirely in Chinese or other non-English languages.
---

# English Coach

## Mark the displayed word as learned

Handle this before coaching. If the entire trimmed message is `statusline --known`
or the user asks to mark the displayed vocabulary word as learned, run
`python3 "<skill-dir>/scripts/vocab.py" known` once, replacing `<skill-dir>` with
the directory containing this SKILL.md. Skip the statusline MCP tool.
Report the word returned by the script or its error, then stop. Never retry
automatically because success advances the displayed word. A question about
the shortcut alone does not authorize changing the vocabulary.

> ⚠️ **ALWAYS invoke this skill via the Skill tool BEFORE answering any English message — even if the message is a question *about* this skill itself. The only exception is a bare command or acknowledgement, described below.**

Read `config.json` beside this SKILL.md for defaults. If `~/english-coach/config.json` exists, override only the fields it specifies, including individual fields within `user_background`. Tailor coaching to `english_level`, `target`, and `needs` under `user_background`. The bundled file also serves as a template. Never edit it for personal settings. When asked to customize coaching, create or update the home file, preserving unrelated settings.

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

### When to Skip Coaching

Skip all four steps and reply normally when the message is only a bare command, a single simple instruction, or an acknowledgement, and it has no language mistake worth correcting. Judge the message by its content, not only by its length:

| Message | Coaching |
|---|---|
| "commit, push", "ok", "yes", "run tests" | Skip |
| "fix the bug and push it" (one correct instruction) | Skip |
| "how to undo last commit?" (question with mistakes) | Coach |
| "please help me to check this codes" (instruction with mistakes) | Coach |

- Terse command style is not a mistake: ignore missing articles, objects, "and", capitals, and punctuation in a bare command
- A question about this skill → coach
- Unsure → coach

---

## Step 2 — Do the Task

Complete the task. Annotations and translations belong in the chat reply only. Never put them in code, files, commit messages, or text drafted for the user to send.

**Annotate** unfamiliar words inline at first occurrence in plain text:

> `**word** /pronunciation/ (中文翻译)`

- Only words a learner at the configured `english_level` would find unfamiliar
- Include familiar words used in a less familiar sense, with the meaning they have here: `a **sound** /saʊnd/ (合理的) design`
- First occurrence only; skip basic words (file, run, test, code) in their usual sense
- Never annotate inside headings, bold labels, or bold summary sentences: no pronunciation, Chinese gloss, or extra `**` around the word there. Annotate the word at its first occurrence in plain text instead. The Chinese translation after a heading or summary is still required
- Never add an English term to a Chinese translation unless it appears in the English text being translated. If a term is worth teaching, use it in the English sentence itself
- If an unfamiliar word appears only in a heading or bold text, put its pronunciation at the end of the Chinese translation that follows, after the closing `**`: `**Run in shadow mode.** (影子模式：只比较，不返回缓存数据。shadow mode /ˈʃædəʊ məʊd/)`. In a `#` heading, which has no plain part, put it in the first line below the heading: `(shadow mode /ˈʃædəʊ məʊd/ 影子模式)`

**Summarize** each point when the reply has several: give it a heading or opening sentence that makes sense on its own. Do not force this on a short reply.

**Translate** the parts the user must not miss. Put the Chinese right after the English, so the user reads the English first:

> The migration is safe to run. (这次迁移可以放心执行。)

- **Translate conclusions and advice in full.** Advice is anything that tells the user what to do, choose, or avoid: suggestions, recommendations, next steps, and warnings. Translate every sentence of it, including the reasons, conditions, numbers, and exceptions. Never shorten it to a summary. This applies wherever the advice appears, including inside a detail paragraph, a list item, or a table cell
- Put the translation after each short paragraph or list item of advice, not in one block at the end. If a bold summary starts the item, translate the summary and the advice after it together, once, at the end of the item
- Also translate the heading or one-sentence summary of every other point, and questions the user must answer
- Leave other details, tables, code, and logs untranslated

---

## Step 3 — Vocabulary Block

```
📚 **Vocabulary to Remember**

| Word / Phrase | Pronunciation | Chinese | Example |
|---|---|---|---|
| <word> | /<IPA>/ | <中文> | <tech/work example sentence> |
```

Choose the words after the Step 2 text is final. Every item must come from a Step 1 correction or from the English in that text. Before saving, find the source words of each item there, and drop any item you cannot find: a related term, or one that appears only inside a Chinese translation, does not count. Base forms and patterns are fine: "checked it against the log" → "check A against B". Prefer the sentence from the reply as the example.

Pick 3–6 items for a short reply and up to 12 for a long one. A long reply has 3 or more key points or more than about 300 English words. List fewer rather than pad with basic words. Those you corrected in Step 1 matter most, because the user tried to use them and got them wrong:

1. **Corrections first.** List the corrected form, never the mistake, as a reusable phrase: "take priority over", not "should take priority over the words". Include basic words if the user misused them. Skip pure typos, punctuation, and capitalization. They count toward the limit; if there are too many, keep the most useful.
2. **Then your conclusions and advice in Step 2.** Fill the remaining places from these sentences first, because they are what the user will act on and repeat to colleagues.
3. **Then the rest of the Step 2 response**, only if places are left.

For 2 and 3, prioritize jargon, workplace phrases, idioms, collocations ("check A against B"), and familiar words in a new sense. Skip basic words in their usual sense.

If a word has a technical or less common meaning here that differs from its everyday meaning, list it as a short phrase that shows the meaning, even if the word itself may be new to the user: "a sound design" (合理的设计), not "sound"; "stale data" (过期数据), not "stale"; "staged changes" (已暂存的改动), not "staged". Technical verbs and nouns follow the same rule: "invalidate the cache", not "invalidate"; "TTL jitter", not "jitter". Before saving, check every single-word item: keep it as one word only if its everyday dictionary meaning is the meaning here, such as "discard"; otherwise expand it with the words around it in the text. The script stores one meaning per entry, so the bare word would be counted as a repeat of the old meaning and the new one would be lost.

After a long reply, add 0–2 reusable sentence patterns from the Step 2 text below the table, preferring sentences that give a conclusion or advice. Omit the section if no pattern is worth reusing. Strip topic words so the pattern works in any conversation, and keep it within 25 characters so the status line can show it with its Chinese: "X makes sense when Y", not "A split makes sense when X is a real, measured problem". Do not repeat collocations from the table. List the most useful pattern first: Step 4 saves only that one, and it counts toward the limit of 12:

```
**Sentence Patterns**
- <pattern with placeholders, e.g. "X is safe to run as long as Y."> — <中文>
```

---

## Step 4 — Save the Vocabulary

Pass the Step 3 table items, plus the first sentence pattern if there is one, to `scripts/vocab.py`, one JSON object per line. For the pattern, use its short form without a final period as `word`, omit `ipa`, and use the original sentence from the reply as `example`: `{"word":"X can be worse than Y","zh":"X 可能比 Y 更糟","example":"A slow Redis can be worse than a dead one."}`. Replace `<skill-dir>` with the actual directory of this SKILL.md. Add `"corrected":true` to words that come from the Step 1 corrections, and only to those, so the status line shows them more often.

```bash
SKILL_DIR="<skill-dir>"
PY=
for c in python3 python; do
  "$c" -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1 && { PY=$c; break; }
done
[ -n "$PY" ] || { echo "english-coach: Python 3.9+ not found" >&2; exit 1; }
"$PY" "$SKILL_DIR/scripts/vocab.py" add << 'VOCAB_EOF'
{"word":"take priority over","ipa":"teɪk praɪˈɒrəti ˈəʊvə","zh":"优先于","example":"Security fixes take priority over new features.","corrected":true}
{"word":"ascending","ipa":"əˈsendɪŋ","zh":"升序的","example":"Sort the results in ascending order."}
VOCAB_EOF
```

The script saves each word once and increases its `count` when it appears again. Report the numbers it prints:

- Success: `✅ Added N words, M already saved: <path>`
- Failure: say the words were not saved and give the error. Do not write them to another file.
