"""Offline tests for native session handoff and local conversation state."""
import importlib.util
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

server = Path(__file__).resolve().parents[1] / "plugins/deepseek-harness/server/dsh_mcp.py"
spec = importlib.util.spec_from_file_location("twinrelay_conversation", server)
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


@unittest.skipUnless(os.name == "nt", "TwinRelay session locking uses Windows byte-range locks")
class ConversationTests(unittest.TestCase):
    def test_native_sessions_and_peer_context_share_a_workspace(self):
        with TemporaryDirectory() as directory, patch.dict(os.environ, {"TWINRELAY_DATA_HOME": directory}):
            with patch.object(bridge, "run_dsh", side_effect=[
                bridge.native_result("dsh original answer", "dsh-native"),
                bridge.native_result("dsh follow-up answer", "dsh-native"),
            ]) as dsh, patch.object(bridge, "run_codex",
                                   return_value=bridge.native_result("codex original answer", "codex-native")) as codex:
                first = bridge.relay_message("Initial DSH task", target="deepseek-harness")["structuredContent"]
                identity = first["conversationId"]
                self.assertTrue(Path(first["workspace"]).is_dir())
                bridge.relay_message("Codex task", conversation_id=identity, target="codex")
                bridge.relay_message("DSH follow-up", conversation_id=identity, target="deepseek-harness")
                self.assertIn("dsh original answer", codex.call_args.args[0])
                self.assertIn("codex original answer", dsh.call_args.args[0])
                self.assertNotIn("dsh original answer", dsh.call_args.args[0])
                self.assertEqual(dsh.call_args.kwargs["session_id"], "dsh-native")
                self.assertEqual(codex.call_args.args[1], Path(first["workspace"]))
            info = bridge.conversation_info(identity)["structuredContent"]
            self.assertEqual(info["turnCount"], 3)
            self.assertEqual(info["sessions"], {"codex": "codex-native", "deepseek-harness": "dsh-native"})

    def test_native_failure_returns_id_without_advancing_history(self):
        with TemporaryDirectory() as directory, patch.dict(os.environ, {"TWINRELAY_DATA_HOME": directory}):
            with patch.object(bridge, "run_codex", return_value=bridge.result("offline", True)):
                failure = bridge.relay_message("First turn", target="codex")
            self.assertTrue(failure["isError"])
            data = failure["structuredContent"]
            self.assertEqual(data["turnCount"], 0)
            self.assertEqual(data["sessions"], {})
            self.assertFalse(bridge.conversation_info(data["conversationId"])["isError"])

    def test_existing_workspace_is_reused_and_cannot_be_switched(self):
        with TemporaryDirectory() as directory, patch.dict(os.environ, {"TWINRELAY_DATA_HOME": directory}):
            workspace = Path(directory) / "existing"
            workspace.mkdir()
            with patch.object(bridge, "run_dsh", return_value=bridge.native_result("done", "dsh-native")) as dsh:
                data = bridge.relay_message("Task", str(workspace), target="deepseek-harness")["structuredContent"]
                error = bridge.relay_message("Next", directory, conversation_id=data["conversationId"],
                                             target="deepseek-harness")
                self.assertTrue(error["isError"])
                self.assertEqual(dsh.call_count, 1)
                self.assertEqual(data["workspace"], str(workspace.resolve()))
                with bridge.conversation_lock(bridge.conversation_dir(data["conversationId"])):
                    blocked = bridge.relay_message("Concurrent turn", conversation_id=data["conversationId"],
                                                   target="deepseek-harness")
                    self.assertTrue(blocked["isError"])
                    self.assertIn("already has a turn running", blocked["structuredContent"]["text"])

    def test_desktop_mirror_survives_when_native_host_is_offline(self):
        with TemporaryDirectory() as directory, patch.dict(os.environ, {"TWINRELAY_DATA_HOME": directory}):
            with patch.object(bridge, "run_dsh", return_value=bridge.native_result("relay answer", "dsh-native")):
                created = bridge.relay_message("Task", target="deepseek-harness")["structuredContent"]
            state = json.loads((bridge.conversation_dir(created["conversationId"]) / "conversation.json").read_text())
            native = {"target": "deepseek-harness", "source": "desktop", "key": "10",
                      "task": "typed on desktop", "answer": "desktop answer", "at": "2026-12-31T00:00:00+00:00"}
            with patch.object(bridge, "desktop_dsh_turns", return_value=[native]):
                self.assertEqual(len(bridge.linked_turns(state)), 2)
            with patch.object(bridge, "desktop_dsh_turns", return_value=[]):
                self.assertEqual(bridge.linked_turns(state)[-1]["answer"], "desktop answer")

    def test_codex_sync_excludes_relay_markers_with_windows_newlines(self):
        state = {"sessions": {"codex": "codex-native"}, "turns": []}
        def turn(identity, prompt, answer):
            return {"id": identity, "status": "completed", "completedAt": 1700000000,
                    "items": [{"type": "userMessage", "content": [{"type": "text", "text": prompt}]},
                              {"type": "agentMessage", "text": answer}]}
        sample = {"turns": [turn("relay", bridge.CODEX_RELAY_MARKER + "\r\n\r\n" + "relay", "ignore"),
                            turn("native", "typed", "include")]}
        with patch.object(bridge, "read_codex_thread", return_value=sample):
            self.assertEqual([row["answer"] for row in bridge.codex_native_turns(state)], ["include"])

    def test_known_codex_app_delivery_is_text_and_other_tool_output_is_ignored(self):
        item = {"type": "functionCallOutput", "namespace": "codex_app",
                "name": "send_message_to_thread", "kind": "delegation",
                "output": "<codex_delegation><source_thread_id>12345678-1234-1234-1234-123456789abc"
                          "</source_thread_id><input>synthetic prompt</input></codex_delegation>"}
        self.assertEqual(bridge.codex_app_delegation(item), "synthetic prompt")
        self.assertIsNone(bridge.codex_app_delegation(dict(item, namespace="unrelated_tool")))

    def test_linked_work_answer_is_preserved_beyond_old_short_preview(self):
        answer = "detailed review " * 340
        with TemporaryDirectory() as directory, patch.dict(os.environ, {"TWINRELAY_DATA_HOME": directory}):
            with patch.object(bridge, "run_codex", return_value=bridge.native_result(answer, "native-codex")), \
                 patch.object(bridge, "show_codex_thread", return_value=True):
                created = bridge.relay_message("Review code", target="codex")["structuredContent"]
            record = bridge.conversation_dir(created["conversationId"]) / "conversation.json"
            saved = json.loads(record.read_text(encoding="utf-8"))
            self.assertEqual(saved["turns"][0]["answer"], answer)
