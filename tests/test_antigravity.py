"""No real CLI, model calls, user settings, or network access are used."""
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/antigravity"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


timestamps = load("agy_timestamps", PLUGIN / "scripts/timestamp.py")
installer = load("agy_timestamp_installer", PLUGIN / "install.py")


class AntigravityTimestampTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.transcript = self.root / "transcript_full.jsonl"
        self.state = self.root / "state"
        self.payload = {"conversationId": "test-conversation", "rootConversationId": "test-conversation",
                        "transcriptPath": str(self.transcript), "lastUserInput": "Repeat this"}
        self.rows(self.user(0))

    @staticmethod
    def user(step, when="2026-12-03T01:02:03Z"):
        return {"type": "USER_INPUT", "source": "USER_EXPLICIT", "status": "DONE",
                "step_index": step, "created_at": when, "content": "Repeat this"}

    @staticmethod
    def response(step, content="Done"):
        return {"type": "PLANNER_RESPONSE", "status": "DONE", "step_index": step,
                "created_at": "2026-12-03T01:02:10Z", "content": content}

    def rows(self, *rows, append=False):
        with self.transcript.open("a" if append else "w") as stream:
            stream.writelines(json.dumps(row) + "\n" for row in rows)

    def hook(self, event, **fields):
        return timestamps.hook(event, {**self.payload, **fields}, state_dir=self.state, interactive=True)

    def stamp(self, kind):
        stamp = self.saved()[kind + "_stamp"]
        self.assertRegex(stamp, r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")
        return stamp

    def saved(self):
        return json.loads(next(self.state.glob("*.json")).read_text())

    def statusline(self, **fields):
        return timestamps.statusline({"conversation_id": self.payload["conversationId"], **fields},
                                     state_dir=self.state, interactive=True)

    def test_prompt_is_saved_only_once_per_user_step_without_injection(self):
        self.assertEqual(self.hook("PreInvocation", invocationNum=0, initialNumSteps=1), {})
        self.stamp("prompt")
        before = self.saved()
        self.assertEqual(self.hook("PreInvocation", invocationNum=1, initialNumSteps=5), {})
        self.assertEqual(self.saved(), before)
        self.rows(self.response(5), append=True)
        self.hook("PostInvocation", initialNumSteps=5)
        self.stamp("response")
        self.rows(self.user(6), append=True)
        self.assertEqual(self.hook("PreInvocation", invocationNum=0, initialNumSteps=7), {})
        self.assertEqual(self.saved()["prompt"][0], 6)
        self.assertEqual(self.saved()["response_stamp"], "")
        self.stamp("prompt")
        self.assertEqual(self.hook("PreInvocation", invocationNum=1, initialNumSteps=10), {})

    def test_each_new_text_response_is_stamped_once_and_tool_only_is_skipped(self):
        self.hook("PreInvocation")
        self.rows(self.response(1, ""), append=True)
        self.assertEqual(self.hook("PostInvocation", initialNumSteps=1), {})
        self.assertEqual(self.saved()["response_stamp"], "")
        self.rows(self.response(3), append=True)
        self.assertEqual(self.hook("PostInvocation", initialNumSteps=3), {})
        self.stamp("response")
        before = self.saved()
        self.assertEqual(self.hook("PostInvocation", initialNumSteps=3), {})
        self.assertEqual(self.saved(), before)
        self.rows(self.response(4, "Another response"), append=True)
        self.assertEqual(self.hook("PostInvocation", initialNumSteps=4), {})
        self.assertEqual(self.saved()["response"][0], 4)

    def test_old_response_is_not_stamped_for_a_new_prompt_or_later_invocation(self):
        self.rows(self.user(0), self.response(1), self.user(2))
        self.assertEqual(self.hook("PostInvocation", initialNumSteps=3), {})
        self.rows(self.user(0), self.response(1))
        self.assertEqual(self.hook("PostInvocation", initialNumSteps=3), {})
        self.assertEqual(list(self.state.glob("*.json")), [])

    def test_response_stamp_uses_completion_clock_and_prompt_uses_send_time(self):
        with patch.object(timestamps, "datetime", wraps=timestamps.datetime) as clock:
            clock.now.return_value = timestamps.datetime.fromisoformat("2030-01-02T03:04:05+00:00")
            self.rows(self.user(0), self.response(1))
            self.assertEqual(self.hook("PostInvocation", initialNumSteps=1), {})
            stamp = self.stamp("response")
            self.assertEqual(stamp, clock.now.return_value.astimezone().strftime("%Y-%m-%d %H:%M:%S"))
        self.hook("PreInvocation")
        prompt = self.stamp("prompt")
        self.assertEqual(prompt, timestamps.datetime.fromisoformat("2026-12-03T01:02:03+00:00").astimezone().strftime("%Y-%m-%d %H:%M:%S"))

    def test_state_does_not_contain_conversation_content(self):
        self.hook("PreInvocation")
        saved = next(self.state.glob("*.json"))
        self.assertNotIn("Repeat this", saved.read_text())
        self.assertEqual(saved.stat().st_mode & 0o777, 0o600)
        self.assertEqual(set(json.loads(saved.read_text())), {"prompt", "prompt_stamp", "response_stamp"})

    def test_statusline_shows_current_conversation_and_pending_response(self):
        self.assertEqual(self.statusline(), "")
        self.hook("PreInvocation")
        self.assertEqual(self.statusline(), "↑ " + self.stamp("prompt") + " · ✓ —")
        self.rows(self.response(1), append=True)
        self.hook("PostInvocation", initialNumSteps=1)
        self.assertEqual(self.statusline(), "↑ " + self.stamp("prompt") + " · ✓ " + self.stamp("response"))
        self.assertEqual(self.statusline(conversation_id="unrelated-conversation"), "")
        self.assertEqual(self.statusline(conversation_id="", session_id=self.payload["conversationId"]), self.statusline())
        self.assertEqual(timestamps.statusline({"conversation_id": self.payload["conversationId"]},
                                             state_dir=self.state, interactive=False), "")

    def test_statusline_rejects_corrupt_state_and_terminal_sequences(self):
        self.hook("PreInvocation")
        path = next(self.state.glob("*.json"))
        path.write_text(json.dumps({"prompt_stamp": "\u001b[31mspoof"}))
        self.assertEqual(self.statusline(), "")
        path.write_text("[1,2]")
        self.assertEqual(self.statusline(), "")

    def test_subagents_and_headless_write_no_state(self):
        self.assertEqual(self.hook("PreInvocation", rootConversationId="parent-conversation"), {})
        self.assertEqual(timestamps.hook("PreInvocation", self.payload, state_dir=self.state, interactive=False), {})
        self.assertFalse(self.state.exists())

    def test_headless_mode_variants_and_unknown_process_fail_closed(self):
        for args in ("-p hello", "--print hello", "--print=hello", "-p=hello", "--prompt hello",
                     "--prompt=hello", "acp", "--input-format stream-json", "--input-format=stream-json"):
            table = {20: (10, "sh -c python3 timestamp.py"), 10: (1, "/opt/bin/agy " + args)}
            self.assertFalse(timestamps.interactive_cli(20, table), args)
        for args in ("", "--prompt-interactive hello", "--prompt-interactive acp", "-i hello", "--resume conversation"):
            self.assertTrue(timestamps.interactive_cli(20, {20: (10, "sh -c hook"), 10: (1, "/opt/bin/agy " + args)}), args)
        self.assertFalse(timestamps.interactive_cli(20, {20: (1, "unrelated-process")}))
        with patch.object(timestamps.subprocess, "run", side_effect=subprocess.TimeoutExpired("ps", 0.5)):
            self.assertFalse(timestamps.interactive_cli())

    def test_malformed_input_and_unsupported_hooks_are_empty(self):
        self.assertEqual(self.hook("Stop"), {})
        self.assertEqual(self.hook("PreToolUse"), {})
        self.transcript.write_text('{"partial":')
        self.assertEqual(self.hook("PreInvocation"), {})
        run = subprocess.run([sys.executable, str(PLUGIN / "scripts/timestamp.py"), "PreInvocation"],
                             input="not json", text=True, capture_output=True, check=True)
        self.assertEqual(run.stdout, "{}\n")
        self.assertEqual(run.stderr, "")
        run = subprocess.run([sys.executable, str(PLUGIN / "scripts/timestamp.py"), "statusline"],
                             input="not json", text=True, capture_output=True, check=True)
        self.assertEqual(run.stdout, "")
        self.assertEqual(run.stderr, "")

    def test_template_contains_only_observation_hooks(self):
        hooks = json.loads((PLUGIN / "hooks.json").read_text())["agent-said-at"]
        self.assertEqual(set(hooks), {"PreInvocation", "PostInvocation"})

    def test_install_is_idempotent_and_preserves_existing_madison_hooks(self):
        target = self.root / ".gemini/config/hooks.json"
        target.parent.mkdir(parents=True)
        existing = {"madison": {"Stop": [{"type": "command", "command": "python3 collector.py"}]},
                    "custom": {"enabled": False}}
        target.write_text(json.dumps(existing))
        settings = self.root / ".gemini/antigravity-cli/settings.json"
        settings.parent.mkdir(parents=True)
        settings.write_text('{"model":"example-model","orchestrator":{"enabled":true}}')
        original_settings = json.loads(settings.read_text())
        path, changed = installer.install(self.root)
        self.assertEqual(path, target)
        self.assertTrue(changed)
        after = json.loads(target.read_text())
        for key in existing:
            self.assertEqual(after[key], existing[key])
        command = after["agent-said-at"]["PreInvocation"][0]["command"]
        self.assertIn(str(self.root / ".local/share/agent-said-at/antigravity/scripts/timestamp.py"), command)
        status = json.loads(settings.read_text())["statusLine"]
        self.assertTrue(status["stack_with_default"])
        self.assertEqual(status["command"], command.rsplit(" ", 1)[0] + " statusline")
        for key, value in original_settings.items():
            self.assertEqual(json.loads(settings.read_text())[key], value)
        self.assertFalse(installer.install(self.root)[1])
        self.assertEqual(len(list(target.parent.glob("hooks.json.bak-agent-said-at-*"))), 1)
        self.assertTrue(installer.install(self.root, uninstall=True)[1])
        self.assertEqual(json.loads(target.read_text()), existing)
        self.assertEqual(json.loads(settings.read_text()), original_settings)
        self.assertFalse((self.root / ".local/share/agent-said-at/antigravity/scripts/timestamp.py").exists())

    def test_custom_statusline_conflict_changes_nothing(self):
        settings = self.root / ".gemini/antigravity-cli/settings.json"
        settings.parent.mkdir(parents=True)
        original = '{"statusLine":{"command":"existing-statusline","enabled":false}}'
        settings.write_text(original)
        with self.assertRaisesRegex(ValueError, "custom statusLine already exists"):
            installer.install(self.root)
        self.assertEqual(settings.read_text(), original)
        self.assertFalse((self.root / ".gemini/config/hooks.json").exists())
        self.assertFalse((self.root / ".local/share/agent-said-at").exists())

    def test_uninstall_preserves_user_replacement_statusline(self):
        installer.install(self.root)
        settings = self.root / ".gemini/antigravity-cli/settings.json"
        replacement = {"statusLine": {"command": "new-user-command", "padding": 2}}
        settings.write_text(json.dumps(replacement))
        installer.install(self.root, uninstall=True)
        self.assertEqual(json.loads(settings.read_text()), replacement)

    def test_update_keeps_disabled_preference_and_config_symlink(self):
        actual = self.root / "shared/hooks.json"
        actual.parent.mkdir()
        actual.write_text('{"agent-said-at":{"enabled":false},"madison":{}}')
        target = self.root / ".gemini/config/hooks.json"
        target.parent.mkdir(parents=True)
        target.symlink_to(actual)
        installer.install(self.root)
        self.assertTrue(target.is_symlink())
        self.assertIs(json.loads(actual.read_text())["agent-said-at"]["enabled"], False)
        self.assertIn("madison", json.loads(actual.read_text()))

    def test_invalid_configuration_is_never_overwritten(self):
        target = self.root / ".gemini/config/hooks.json"
        target.parent.mkdir(parents=True)
        target.write_text("not json")
        with self.assertRaises(ValueError):
            installer.install(self.root)
        self.assertEqual(target.read_text(), "not json")
        self.assertFalse((self.root / ".local/share/agent-said-at").exists())


if __name__ == "__main__":
    unittest.main()
