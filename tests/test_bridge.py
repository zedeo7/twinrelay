import importlib.util
import os
from pathlib import Path
import unittest
from unittest.mock import patch

server = Path(__file__).resolve().parents[1] / "plugins/deepseek-harness/server/dsh_mcp.py"
spec = importlib.util.spec_from_file_location("twinrelay", server)
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


class RelayTests(unittest.TestCase):
    def test_preview_does_not_send_or_return_prompt(self):
        with patch.object(bridge.subprocess, "run", side_effect=AssertionError):
            response = bridge.preview_task("example task", label="preview")
        self.assertEqual(response["structuredContent"]["modelRequests"], 0)
        self.assertNotIn("example task", response["content"][0]["text"])

    def test_invalid_workspace_is_rejected(self):
        self.assertTrue(bridge.run_task("task", "relative")["isError"])

    def test_compare_preserves_independent_failure(self):
        def answer(task, workspace, label, *, reverse):
            return bridge.result("codex answer" if reverse else "offline", not reverse)

        with patch.object(bridge, "run_task", side_effect=answer):
            response = bridge.compare_answers("task", label="check")
        self.assertFalse(response["isError"])
        answers = response["structuredContent"]["answers"]
        self.assertEqual([item["target"] for item in answers], ["codex", "deepseek-harness"])
        self.assertEqual([item["ok"] for item in answers], [True, False])

    def test_legacy_batch_content_is_valid_json_with_long_answers(self):
        import json
        with patch.object(bridge, "run_task", return_value=bridge.result("x" * 16000)):
            response = bridge.run_batch([{"task": "first"}, {"task": "second"}])
        self.assertEqual(json.loads(response["content"][0]["text"])["succeeded"], 2)

    def test_delegated_process_cannot_compare(self):
        with patch.dict(os.environ, {"DSH_CODEX_DELEGATED": "1"}):
            self.assertTrue(bridge.compare_answers("task")["isError"])

    def test_preview_and_comparison_are_discoverable(self):
        tools = bridge.respond({"method": "tools/list"})["tools"]
        self.assertTrue({"preview_task", "compare_answers"} <= {tool["name"] for tool in tools})
