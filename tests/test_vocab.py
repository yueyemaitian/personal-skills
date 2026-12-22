import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "english-coach"


class Vocabulary(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)
        self.script = self.home / "scripts" / "vocab.py"
        self.script.parent.mkdir()
        shutil.copy(SKILL / "scripts" / "vocab.py", self.script)
        self.defaults = Path(shutil.copy(SKILL / "config.json", self.home))
        self.config = self.home / "english-coach" / "config.json"
        self.words = self.home / "english-coach" / "vocabulary.jsonl"
        self.env = dict(os.environ, HOME=home.name, USERPROFILE=home.name)
        self.env.pop("VOCAB_ROTATE_SECONDS", None)

    def start(self, *args):
        return subprocess.Popen([sys.executable, self.script, *args], env=self.env,
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, encoding="utf-8")

    def run_vocab(self, *args, text="", code=0):
        process = self.start(*args)
        out, err = process.communicate(text)
        self.assertEqual(process.returncode, code, err)
        return err if code else out.strip()

    def add(self, *words):
        return self.run_vocab("add", text=self.lines(*words))

    def lines(self, *words):
        return "".join(json.dumps({"word": w, "ipa": "/x/", "zh": "词",
                                   "example": f"Use {w}."}, ensure_ascii=False) + "\n" for w in words)

    def saved(self):
        return [json.loads(line) for line in self.words.read_text(encoding="utf-8").splitlines()]

    def test_add_skips_duplicates_even_when_known(self):
        self.assertTrue(self.add("one", "two").startswith("Added 2, already saved 0"))
        self.run_vocab("known", "one")
        self.assertTrue(self.add(" ONE ", "three", "Three").startswith("Added 1, already saved 2"))
        self.assertEqual([(e["word"], e["known"], e["count"]) for e in self.saved()],
                         [("one", True, 2), ("two", False, 1), ("three", False, 2)])

    def test_entry_without_count(self):
        self.words.parent.mkdir()
        self.words.write_text('{"word": "one", "zh": "一"}\n', encoding="utf-8")
        self.add("one")
        self.assertEqual(self.saved(), [{"word": "one", "zh": "一", "count": 2}])

    def test_bad_input_changes_nothing(self):
        self.add("one")
        before = self.words.read_bytes()
        self.run_vocab("add", text=self.lines("two") + "oops\n", code=1)
        self.run_vocab("add", text='{"word":"two"}', code=1)
        self.run_vocab("add", text='{"word":"two","zh":"二"}', code=1)
        self.assertEqual(self.words.read_bytes(), before)

    def test_bundled_config_without_home_copy(self):
        self.words = self.home / "bundled.jsonl"
        self.defaults.write_text('{"vocabulary_file":"~/bundled.jsonl"}')
        self.add("one")
        self.assertEqual(self.saved()[0]["word"], "one")
        self.assertFalse(self.config.exists())

    def test_home_config_controls_add_and_rotation(self):
        self.config.parent.mkdir()
        self.config.write_text('{"vocabulary_file":"~/custom/words.jsonl"}')
        self.add("one")
        self.assertTrue((self.home / "custom/words.jsonl").exists())
        self.assertFalse(self.words.exists())
        self.assertIn("one", self.run_vocab("current"))

    def test_profile_only_uses_default_path(self):
        self.config.parent.mkdir()
        self.words = self.home / "fallback.jsonl"
        self.defaults.write_text('{"vocabulary_file":"~/fallback.jsonl"}')
        self.config.write_text('{"user_background":{"target":"work"}}')
        self.add("one")
        self.assertEqual(self.saved()[0]["word"], "one")

    def test_broken_config_is_reported(self):
        self.config.parent.mkdir()
        for invalid in ("{", "[]"):
            self.config.write_text(invalid)
            self.assertIn(str(self.config), self.run_vocab("add", text=self.lines("one"), code=1))
            self.assertFalse(self.words.exists())

    def test_rotation_and_marks(self):
        self.assertEqual(self.run_vocab("current"), "")
        self.run_vocab("known", code=1)
        self.add("one", "two", "three")
        self.assertEqual(self.run_vocab("current"), "one /x/ 词\nUse one.")
        self.assertEqual(self.run_vocab("current"), "one /x/ 词\nUse one.")
        self.assertEqual(self.run_vocab("prev"), "three /x/ 词\nUse three.")
        self.assertEqual(self.run_vocab("next"), "one /x/ 词\nUse one.")
        self.assertEqual(self.run_vocab("known"), "Marked as known: one")
        self.assertEqual(self.run_vocab("current"), "two /x/ 词\nUse two.")
        self.run_vocab("known", "three")
        self.assertEqual(self.run_vocab("next"), "two /x/ 词\nUse two.")
        self.run_vocab("known")
        self.assertEqual(self.run_vocab("current"), "")
        self.run_vocab("unknown", "one")
        self.assertEqual(self.run_vocab("current"), "one /x/ 词\nUse one.")

    def add_corrected(self, *words):
        text = "".join(json.dumps(dict(json.loads(line), corrected=True)) + "\n"
                       for line in self.lines(*words).splitlines())
        return self.run_vocab("add", text=text)

    def show(self, command, times):
        return [self.run_vocab(command).split()[0] for _ in range(times)]

    def test_corrected_words_alternate_with_others(self):
        self.add("a", "b", "c", "d")
        self.add_corrected("X", "Y")
        shown = self.show("next", 8)
        self.assertEqual(shown, ["X", "a", "Y", "b", "X", "c", "Y", "d"])
        self.assertEqual(self.show("prev", 7), shown[-2::-1])
        self.assertEqual(self.show("next", 3), shown[1:4])
        self.run_vocab("known", "X")
        self.run_vocab("known", "Y")
        self.assertEqual(self.show("next", 4), ["c", "d", "a", "b"])

    def test_many_corrected_words_still_appear_more_often(self):
        self.add("a", "b")
        self.add_corrected("U", "V", "W", "X")
        shown = self.show("next", 20)
        self.assertEqual({w: shown.count(w) for w in "abUVWX"},
                         {"a": 2, "b": 2, "U": 4, "V": 4, "W": 4, "X": 4})
        self.assertEqual(self.show("prev", 19), shown[-2::-1])

    def test_corrected_mark_is_kept(self):
        self.add("one", "two")
        self.add_corrected("one")
        self.add("one")
        self.assertEqual([(e["count"], e.get("corrected")) for e in self.saved()],
                         [(3, True), (1, None)])
        self.run_vocab("add", text=self.lines("x").replace("}", ', "corrected": "yes"}'), code=1)

    def test_old_state_continues(self):
        self.add("a", "b", "c")
        self.add_corrected("X")
        self.words.with_suffix(".state.json").write_text('{"word": "b", "since": 0}')
        self.assertEqual(self.show("next", 3), ["X", "c", "X"])

    def test_word_changes_after_interval(self):
        self.add("one", "two")
        self.run_vocab("current")
        state = self.words.with_suffix(".state.json")
        state.write_text(json.dumps({"word": "one", "since": 0}))
        self.assertEqual(self.run_vocab("current"), "two /x/ 词\nUse two.")

    def test_long_entry_is_shortened(self):
        self.run_vocab("add", text=json.dumps(
            {"word": "pick up where we left off", "ipa": "x" * 20, "zh": "从上次停下的地方继续",
             "example": "y" * 101}))
        self.assertEqual(self.run_vocab("current"), "pick up where we left off 从上次停下的…\n" + "y" * 99 + "…")

    def test_repeated_word_shows_count(self):
        self.add("one")
        self.add("one")
        self.assertEqual(self.run_vocab("current"), "one /x/ 词 ×2\nUse one.")
        text = json.dumps({"word": "w" * 30, "zh": "从上次停下的地方继续", "example": "y"})
        self.run_vocab("add", text=text + "\n" + text)
        self.assertEqual(self.run_vocab("next"), "w" * 30 + " 从上… ×2\ny")

    def test_concurrent_adds_of_one_word(self):
        jobs = [(self.start("add"), self.lines("same", f"word{i}")) for i in range(12)]
        for process, text in jobs:
            process.stdin.write(text)
            process.stdin.close()
        for process, _ in jobs:
            self.assertEqual(process.wait(), 0, process.stderr.read())
            process.stdout.close()
            process.stderr.close()
        counts = {e["word"]: e["count"] for e in self.saved()}
        self.assertEqual(counts, {"same": 12, **{f"word{i}": 1 for i in range(12)}})

    def test_migrate(self):
        self.words.parent.mkdir()
        old = self.words.with_name("english-vocabulary.md")
        table = ("## 2026-12-18 — hi\n\n| Word | Pronunciation | Chinese | Example |\n"
                 "|---|---|---|---|\n| and/or | /x/ | 和/或 | a \\| b |\n| And/Or | /x/ | 和/或 | c |\n")
        old.write_text(table, encoding="utf-8")
        self.assertTrue(self.run_vocab("migrate").startswith("Added 1, already saved 1"))
        self.assertEqual(self.saved(), [{"word": "and/or", "ipa": "x", "zh": "和/或",
                                         "example": "a | b", "added": "2026-12-18", "known": False,
                                         "count": 2}])
        before = self.words.read_bytes()
        self.run_vocab("migrate")
        self.assertEqual(self.words.read_bytes(), before)
        self.assertEqual(old.read_text(encoding="utf-8"), table)
        old.write_text(table + "| broken |\n", encoding="utf-8")
        self.assertIn("7", self.run_vocab("migrate", code=1))


if __name__ == "__main__":
    unittest.main()
