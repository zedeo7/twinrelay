import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "plugins/dsh-twinrelay/server/dsh_mcp.py"
FAKE = ROOT / "tests/fake_codex.cmd"
spec = importlib.util.spec_from_file_location("twinrelay_integration", SERVER)
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


@unittest.skipUnless(os.name == "nt", "The fake Codex executable is a Windows command wrapper")
class FakeCodexIntegrationTests(unittest.TestCase):
    def environment(self, directory, mode="success"):
        return {
            "DSH_BRIDGE_CODEX": str(FAKE),
            "TWINRELAY_TEST_PYTHON": sys.executable,
            "FAKE_CODEX_MODE": mode,
            "TWINRELAY_DATA_HOME": str(Path(directory) / "data"),
            "TWINRELAY_STATE_HOME": str(Path(directory) / "state"),
            "TWINRELAY_DISABLE_LOG": "1",
        }

    def test_successful_task_uses_the_fake_codex_process(self):
        with TemporaryDirectory() as directory:
            workspace = Path(directory) / "workspace"; workspace.mkdir()
            env = self.environment(directory)
            with patch.dict(os.environ, env):
                os.environ.pop("DSH_CODEX_DELEGATED", None)
                response = bridge.run_task("hello", str(workspace), reverse=True)
            self.assertFalse(response["isError"], response["structuredContent"])
            self.assertIn("FAKE_CODEX_OK", response["structuredContent"]["text"])

    def test_usage_limit_error_is_structured_redacted_and_retryable(self):
        with TemporaryDirectory() as directory:
            workspace = Path(directory) / "workspace"; workspace.mkdir()
            env = self.environment(directory, "usage_limit")
            with patch.dict(os.environ, env):
                os.environ.pop("DSH_CODEX_DELEGATED", None)
                response = bridge.run_task("secret prompt 123", str(workspace), reverse=True)
            error = response["structuredContent"]["error"]
            self.assertTrue(response["isError"])
            self.assertEqual(error["code"], "codex_usage_limit")
            self.assertTrue(error["retryable"])
            self.assertEqual(error["retryHint"], "6:55 PM")
            self.assertNotIn("secret prompt 123", response["content"][0]["text"])
            self.assertNotIn("secret prompt 123", error["detail"])

    def test_auth_busy_sandbox_and_timeout_have_distinct_codes(self):
        expected = {"auth": "codex_auth", "busy": "thread_busy", "sandbox": "sandbox_denied"}
        with TemporaryDirectory() as directory:
            workspace = Path(directory) / "workspace"; workspace.mkdir()
            for mode, code in expected.items():
                with patch.dict(os.environ, self.environment(directory, mode)):
                    os.environ.pop("DSH_CODEX_DELEGATED", None)
                    response = bridge.run_task("hello", str(workspace), reverse=True)
                self.assertEqual(response["structuredContent"]["error"]["code"], code, mode)
            with patch.dict(os.environ, {**self.environment(directory, "sleep"), "FAKE_CODEX_SLEEP": "2"}), \
                    patch.object(bridge, "TIMEOUT", 1):
                os.environ.pop("DSH_CODEX_DELEGATED", None)
                response = bridge.run_task("hello", str(workspace), reverse=True)
            self.assertEqual(response["structuredContent"]["error"]["code"], "timeout")
            self.assertTrue(response["structuredContent"]["error"]["retryable"])

    def test_single_call_cli_uses_fake_codex_end_to_end(self):
        with TemporaryDirectory() as directory:
            env = {**os.environ, **self.environment(directory)}
            env.pop("DSH_CODEX_DELEGATED", None)
            payload = json.dumps({"name": "run_task", "arguments": {"task": "hello"}})
            run = subprocess.run(
                [sys.executable, str(SERVER), "--to-codex", "--call"],
                input=payload, capture_output=True, encoding="utf-8", timeout=30, env=env,
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            answer = json.loads(run.stdout)
            self.assertFalse(answer["isError"], answer["structuredContent"])
            self.assertIn("FAKE_CODEX_OK", answer["structuredContent"]["text"])


if __name__ == "__main__":
    unittest.main()
