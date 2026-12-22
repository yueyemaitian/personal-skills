#!/usr/bin/env python3
"""Manage the vocabulary file and the word shown in the status lines."""

import argparse
import json
import os
import re
import sys
import time
import unicodedata
from contextlib import contextmanager
from datetime import date
from pathlib import Path

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None
    import msvcrt

CONFIG = Path.home() / "english-coach" / "config.json"
DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config.json"
MAX_WIDTH = 40
MAX_EXAMPLE_WIDTH = 100


class VocabError(Exception):
    pass


def vocabulary_path():
    for source in (CONFIG, DEFAULT_CONFIG):
        try:
            config = json.loads(source.read_text(encoding="utf-8"))
            if not isinstance(config, dict):
                raise VocabError(f"expected a JSON object in {source}")
            if source == CONFIG and "vocabulary_file" not in config:
                continue
            path = Path(config["vocabulary_file"]).expanduser().resolve()
            break
        except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
            if source == CONFIG and isinstance(error, FileNotFoundError):
                continue
            raise VocabError(f"cannot read vocabulary_file from {source}: {error!r}")
    if path.suffix != ".jsonl":
        raise VocabError(f"vocabulary_file must end in .jsonl: {path}")
    return path


def state_path(path):
    return path.with_suffix(".state.json")


@contextmanager
def locked(path):
    """Serialize writers. The system releases the lock if a process is killed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(".lock").open("a+b") as stream:
        if fcntl:
            fcntl.flock(stream, fcntl.LOCK_EX)
        else:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
        try:
            yield
        finally:
            if not fcntl:
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def replace(path, text):
    """Replace a file atomically. Call with the lock held."""
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def load(path):
    try:
        lines = path.read_text(encoding="utf-8").split("\n")
    except FileNotFoundError:
        return []
    entries = []
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
            valid = isinstance(entry["word"], str)
        except (ValueError, KeyError, TypeError):
            valid = False
        if not valid:
            raise VocabError(f"invalid entry at {path}:{number}")
        entries.append(entry)
    return entries


def save(path, entries):
    replace(path, "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries))


def load_state(path):
    try:
        state = json.loads(state_path(path).read_text(encoding="utf-8"))
        return state if isinstance(state, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(path, state):
    replace(state_path(path), json.dumps(state, ensure_ascii=False) + "\n")


def clean(value):
    if not isinstance(value, str):
        return ""
    return " ".join("".join(c if c.isprintable() else " " for c in value).split())


def key(word):
    return clean(word).casefold()


def find(entries, word):
    return next((e for e in entries if key(e["word"]) == key(word)), None)


def count(entry):
    """Return how often a word has appeared. Entries saved before counting have 1."""
    value = entry.get("count")
    return value if isinstance(value, int) and value > 0 else 1


def is_corrected(entry):
    return entry.get("corrected") is True


def merge(path, new, importing=False):
    """Save each word once and return the numbers added and already present.

    A repeated word increases its count. An import instead raises the count to
    the number of times the word is in the imported file, so it can be repeated.
    A word that was ever corrected stays marked as corrected.
    """
    appearances = {}
    for entry in new:
        appearances.setdefault(key(entry["word"]), []).append(entry)
    with locked(path):
        entries = load(path)
        saved = {key(e["word"]): e for e in entries}
        added = 0
        for word, group in appearances.items():
            entry = saved.get(word)
            if not entry:
                entry = group[0]
                entry["count"] = len(group)
                entries.append(entry)
                added += 1
            elif importing:
                entry["count"] = max(count(entry), len(group))
            else:
                entry["count"] = count(entry) + len(group)
            if any(is_corrected(e) for e in group):
                entry["corrected"] = True
        save(path, entries)
    return added, len(new) - added


def make_entry(word, ipa, zh, example, added):
    entry = {"word": clean(word), "ipa": clean(ipa).strip("/ "), "zh": clean(zh),
             "example": clean(example), "added": added, "known": False, "count": 1}
    if not entry["word"] or not entry["zh"]:
        raise VocabError("each entry needs a non-empty word and zh")
    return entry


def parse_input(text):
    entries = []
    for number, line in enumerate(text.split("\n"), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except ValueError as error:
            raise VocabError(f"input line {number} is not valid JSON: {error}")
        if not isinstance(item, dict):
            raise VocabError(f"input line {number} is not a JSON object")
        entry = make_entry(item.get("word"), item.get("ipa"), item.get("zh"),
                           item.get("example"), date.today().isoformat())
        if not entry["example"]:
            raise VocabError(f"input line {number} needs an example")
        corrected = item.get("corrected", False)
        if not isinstance(corrected, bool):
            raise VocabError(f"input line {number}: corrected must be true or false")
        if corrected:
            entry["corrected"] = True
        entries.append(entry)
    if not entries:
        raise VocabError("no words on standard input")
    return entries


def parse_markdown(text):
    """Return entries from the old tables and the line numbers that do not fit."""
    entries, skipped = [], []
    added = date.today().isoformat()
    for number, line in enumerate(text.splitlines(), 1):
        heading = re.match(r"## (\d{4}-\d\d-\d\d)", line)
        if heading:
            added = heading.group(1)
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip().replace("\\|", "|")
                 for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if all(re.fullmatch(r":?-+:?", c) for c in cells) or cells[1:2] == ["Pronunciation"]:
            continue
        try:
            word, ipa, zh, example = cells
            entries.append(make_entry(word, ipa, zh, example, added))
        except (ValueError, VocabError):
            skipped.append(number)
    return entries, skipped


def step(entries, word, direction, corrected):
    """Return the nearest unlearned entry of one group before or after word, wrapping around."""
    if not entries:
        return None
    start = next((i for i, e in enumerate(entries) if word and key(e["word"]) == key(word)),
                 -1 if direction > 0 else 0)
    for offset in range(1, len(entries) + 1):
        entry = entries[(start + direction * offset) % len(entries)]
        if not entry.get("known") and is_corrected(entry) == corrected:
            return entry
    return None


def advance(path, entries, direction=1):
    """Show the next or previous word, favoring words corrected in the user's messages.

    Each cycle shows some corrected words and then one other word. The number of
    corrected words makes each of them appear at least twice as often as any
    other word. Each group continues from its own last word.
    """
    state = load_state(path)
    groups = [is_corrected(e) for e in entries if not e.get("known")]
    if not groups:
        save_state(path, {"word": None, "since": int(time.time())})
        return None
    corrected, others = groups.count(True), groups.count(False)
    share = max(1, -(-2 * corrected // others)) if others else 1

    def group(turn):
        return (turn < share and corrected > 0) or not others

    turn = state.get("turn")
    turn = turn % (share + 1) if isinstance(turn, int) else share
    last = state.get("last")
    if not isinstance(last, dict):  # State saved before the words were grouped
        last = dict.fromkeys(("corrected", "other"), state.get("word"))
    last = {name: word for name, word in last.items() if isinstance(word, str)}

    def name(is_correction):
        return "corrected" if is_correction else "other"

    def neighbor(is_correction):
        return step(entries, last.get(name(is_correction)), direction, is_correction)

    entry = None
    if direction < 0:
        # Undo the current turn, then return to the last word of the turn before it.
        current_group = group(turn)
        last[name(current_group)] = neighbor(current_group)["word"]
        entry = find(entries, last.get(name(group((turn - 1) % (share + 1))), ""))
    turn = (turn + direction) % (share + 1)
    target = group(turn)
    if not entry or entry.get("known") or is_corrected(entry) != target:
        entry = neighbor(target)
    last[name(target)] = entry["word"]
    save_state(path, {"word": entry["word"], "since": int(time.time()),
                      "turn": turn, "last": last})
    return entry


def interval():
    try:
        return max(1, int(os.environ.get("VOCAB_ROTATE_SECONDS", "")))
    except ValueError:
        return 180


def active(path, entries):
    """Return the shared current entry while its time lasts."""
    state = load_state(path)
    word, since = state.get("word"), state.get("since")
    if isinstance(word, str) and isinstance(since, (int, float)):
        entry = find(entries, word)
        if entry and not entry.get("known") and 0 <= time.time() - since < interval():
            return entry
    return None


def current():
    path = vocabulary_path()
    entries = load(path)
    if all(e.get("known") for e in entries):
        return None
    entry = active(path, entries)
    if entry:
        return entry
    with locked(path):
        entries = load(path)
        # Another window may have changed the word while this one waited.
        entry = active(path, entries)
        if not entry:
            entry = advance(path, entries)
    return entry


def width(text):
    return sum(0 if unicodedata.combining(c) else
               2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def shorten(text, limit):
    if width(text) <= limit:
        return text
    while width(text) > limit - 1:
        text = text[:-1]
    return text.rstrip() + "…"


def label(entry):
    """Format an entry for a status line, dropping the IPA first if it is long.

    The count of a repeated word comes last and is never cut off.
    """
    suffix = f" ×{count(entry)}" if count(entry) > 1 else ""
    limit = MAX_WIDTH - width(suffix)
    word, ipa, zh = (clean(entry.get(k)) for k in ("word", "ipa", "zh"))
    text = " ".join(filter(None, [word, f"/{ipa}/" if ipa else "", zh]))
    if width(text) > limit:
        text = f"{word} {zh}".strip()
    return shorten(text, limit) + suffix


def example(entry):
    """Format the example for a status line, without the quotes around old ones."""
    text = clean(entry.get("example"))
    if len(text) > 1 and text[0] == text[-1] == '"':
        text = text[1:-1].strip()
    return shorten(text, MAX_EXAMPLE_WIDTH)


def set_known(word, known):
    path = vocabulary_path()
    with locked(path):
        entries = load(path)
        shown = load_state(path).get("word")
        word = word or shown
        if not word:
            raise VocabError("no word is being shown")
        entry = find(entries, word)
        if not entry:
            raise VocabError(f"word not found: {word}")
        entry["known"] = known
        save(path, entries)
        if known and shown and key(shown) == key(word):
            advance(path, entries)
    return entry


def move(direction):
    path = vocabulary_path()
    with locked(path):
        return advance(path, load(path), direction)


def run(args):
    if args.command == "add":
        path = vocabulary_path()
        added, existing = merge(path, parse_input(sys.stdin.buffer.read().decode("utf-8-sig")))
        print(f"Added {added}, already saved {existing}: {path}")
    elif args.command == "migrate":
        path = vocabulary_path()
        source = Path(args.file).expanduser() if args.file else path.with_name("english-vocabulary.md")
        entries, skipped = parse_markdown(source.read_text(encoding="utf-8"))
        added, existing = merge(path, entries, importing=True)
        print(f"Added {added}, already saved {existing}: {path}")
        if skipped:
            raise VocabError(f"could not read these lines of {source}: "
                             + ", ".join(map(str, skipped)))
    elif args.command in ("known", "unknown"):
        entry = set_known(" ".join(args.word), args.command == "known")
        print(f"Marked as {args.command}: {entry['word']}")
    else:
        entry = current() if args.command == "current" else move(1 if args.command == "next" else -1)
        if entry:
            print("\n".join(filter(None, [label(entry), example(entry)])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("add", help="add JSON lines from standard input, counting repeated words")
    commands.add_parser("current", help="print the word to show now")
    commands.add_parser("next", help="show the next word")
    commands.add_parser("prev", help="show the previous word")
    commands.add_parser("known", help="mark a word, by default the current one, as learned"
                        ).add_argument("word", nargs="*")
    commands.add_parser("unknown", help="mark a word as not learned"
                        ).add_argument("word", nargs="+")
    commands.add_parser("migrate", help="import the old Markdown tables"
                        ).add_argument("file", nargs="?")
    args = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    try:
        run(args)
    except (VocabError, OSError, UnicodeError) as error:
        sys.exit(f"vocab: {error}")


if __name__ == "__main__":
    main()
