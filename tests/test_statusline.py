import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "tools" / "statusline"


class StatusLine(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)
        self.env = dict(os.environ, HOME=home.name, CODEX_HOME=home.name,
                        USER="Alice", TZ="UTC")

    def claude(self, state):
        return subprocess.check_output([ROOT / "statusline-claude.sh"],
                                       env=self.env, input=json.dumps(state), text=True)

    def codex(self, thread, limits=None):
        state = {"thread": thread, "account": {"rate_limits": limits or []}}
        params = {"uri": "ui://statusline-codex/footer",
                  "_meta": {"com.openai/codex-statusline-state": state}}
        requests = [{"method": "initialize", "id": 1},
                    {"method": "notifications/initialized"},
                    {"method": "resources/read", "params": params, "id": 2}]
        output = subprocess.check_output(
            [sys.executable, ROOT / "statusline-codex.py"], env=self.env,
            input="".join(json.dumps(r) + "\n" for r in requests), text=True)
        init, reply = map(json.loads, output.splitlines())
        self.assertIn("capabilities", init["result"])
        row = json.loads(reply["result"]["contents"][0]["text"])
        return "  ".join(field["children"][0] for field in row["children"])

    def test_matching_output(self):
        model = {"display_name": "Demo"}
        context = {"used_percentage": 49.9}
        expected = "Demo  🟢 ctx 49%  🟡 5h 50% ⟳ 01:00  🔴 7d 80% ⟳ 01-02 00:00  · Alice"
        self.assertEqual(self.claude({
            "model": model, "context_window": context,
            "rate_limits": {
                "five_hour": {"used_percentage": 50, "resets_at": "1970-01-01T01:00:00Z"},
                "seven_day": {"used_percentage": 80, "resets_at": 86400}}}), expected)
        self.assertEqual(self.codex({"model": model, "usage": {"context": context}}, [{
            "limit_id": "codex",
            "primary_limit": {"used_percent": 50, "resets_at": 3600},
            "secondary_limit": {"used_percent": 80, "resets_at": 86400}}]), expected)

    def test_claude_account_and_cache(self):
        (self.home / ".claude.json").write_text('{"oauthAccount":{"displayName":"Bob"}}')
        window = {"context_window_size": 200, "current_usage": {
            "input_tokens": 10, "cache_creation_input_tokens": 20, "cache_read_input_tokens": 30}}
        self.assertEqual(self.claude({"context_window": window}), "🟢 ctx 30%  · Bob")

    def test_missing_data_and_zero(self):
        self.assertEqual(self.codex({"id": "missing"}), "Codex  · Alice")
        self.assertEqual(self.claude({"context_window": {"used_percentage": 0},
                                      "rate_limits": None}), "🟢 ctx 0%  · Alice")

    def test_codex_log_fallback(self):
        log = self.home / "session.jsonl"
        log.write_text(json.dumps({"payload": {"type": "token_count", "info": {
            "last_token_usage": {"total_tokens": 75}, "model_context_window": 100}}}))
        db = sqlite3.connect(self.home / "state_5.sqlite")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE threads (id TEXT, rollout_path TEXT)")
        db.execute("INSERT INTO threads VALUES ('test', ?)", (str(log),))
        db.commit()
        self.assertEqual(self.codex({"id": "test"}), "Codex  🟡 ctx 75%  · Alice")

    def test_claude_unusable_display_name(self):
        account = {"displayName": "line 1\nline 2", "emailAddress": "carol@example.com"}
        (self.home / ".claude.json").write_text(json.dumps({"oauthAccount": account}))
        self.assertEqual(self.claude({}), "· carol")

    def test_username_fallback(self):
        del self.env["USER"]
        self.env["USERNAME"] = "Dave"
        self.assertEqual(self.claude({}), "· Dave")
        del self.env["USERNAME"]
        self.assertEqual(self.codex({}), "Codex")

    def test_codex_partial_data(self):
        limits = [{"primary_limit": {"resets_at": 3600}, "secondary_limit": {"used_percent": 5}}]
        self.assertEqual(self.codex({"model": None, "usage": None}, limits),
                         "Codex  🟢 7d 5%  · Alice")
        self.assertEqual(self.codex(None), "Codex  · Alice")

    def test_codex_error_codes(self):
        requests = [{"method": "nope", "id": 1},
                    {"method": "resources/read", "params": {"uri": "nope"}, "id": 2},
                    {"method": "ping", "params": [1], "id": 3}]
        output = subprocess.check_output(
            [sys.executable, ROOT / "codex.py"], env=self.env,
            input="".join(json.dumps(r) + "\n" for r in requests), text=True)
        self.assertEqual([json.loads(line)["error"]["code"] for line in output.splitlines()],
                         [-32601, -32602, -32602])

    def test_vocabulary_field(self):
        folder = self.home / "english-coach"
        folder.mkdir()
        words = folder / "vocabulary.jsonl"
        entry = {"word": "ascending", "ipa": "əˈsendɪŋ", "zh": "升序的",
                 "example": '"Sort in ascending order."', "known": False}
        words.write_text(json.dumps(entry), encoding="utf-8")
        self.assertEqual(self.claude({}),
                         "· Alice  · ascending /əˈsendɪŋ/ 升序的  Sort in ascending order.")
        self.assertEqual(self.codex({}),
                         "Codex  · Alice  · ascending /əˈsendɪŋ/ 升序的  Sort in ascending order.")
        words.write_text(json.dumps(dict(entry, known=True)), encoding="utf-8")
        self.assertEqual(self.claude({}), "· Alice")
        words.write_text("broken", encoding="utf-8")
        self.assertEqual(self.claude({}), "· Alice")
