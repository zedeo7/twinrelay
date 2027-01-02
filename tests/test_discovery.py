import importlib.util
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

server = Path(__file__).resolve().parents[1] / "plugins/dsh-twinrelay/server/dsh_mcp.py"
spec = importlib.util.spec_from_file_location("twinrelay_discovery", server)
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


class CodexDiscoveryTests(unittest.TestCase):
    def test_valid_configured_executable_is_used(self):
        with TemporaryDirectory() as directory:
            executable = Path(directory) / "codex.exe"
            executable.write_bytes(b"")
            with patch.dict(os.environ, {"DSH_BRIDGE_CODEX": str(executable)}), patch.object(
                    bridge.shutil, "which", side_effect=AssertionError("PATH should not be consulted")):
                info = bridge.codex_discovery()
            self.assertEqual(info["source"], "configured")
            self.assertEqual(info["executable"], str(executable))
            self.assertTrue(info["configuredPresent"])

    def test_stale_configured_path_falls_back_to_path(self):
        with TemporaryDirectory() as directory:
            executable = Path(directory) / "codex.exe"
            executable.write_bytes(b"")
            stale = Path(directory) / "old-version" / "codex.exe"

            def which(command):
                return str(executable) if command in ("codex.exe", "codex") else None

            with patch.dict(os.environ, {"DSH_BRIDGE_CODEX": str(stale)}), patch.object(
                    bridge.shutil, "which", side_effect=which):
                info = bridge.codex_discovery()
            self.assertEqual(info["source"], "path")
            self.assertEqual(info["executable"], str(executable))
            self.assertFalse(info["configuredPresent"])
            self.assertTrue(info["configured"])

    @unittest.skipUnless(os.name == "nt", "Codex Desktop version directories are a Windows layout")
    def test_stale_pin_uses_newest_codex_desktop_binary_and_reports_it(self):
        with TemporaryDirectory() as directory:
            local = Path(directory)
            root = local / "OpenAI" / "Codex" / "bin"
            older = root / "old-version" / "codex.exe"
            newer = root / "new-version" / "codex.exe"
            stale = root / "removed-version" / "codex.exe"
            for index, executable in enumerate((older, newer)):
                executable.parent.mkdir(parents=True)
                executable.write_bytes(b"")
                timestamp = 1_700_000_000 + index * 100
                os.utime(executable, (timestamp, timestamp))
            with patch.dict(os.environ, {"LOCALAPPDATA": str(local), "DSH_BRIDGE_CODEX": str(stale)}), \
                    patch.object(bridge.shutil, "which", return_value=None), patch.object(bridge, "REVERSE", True):
                info = bridge.codex_discovery()
                status = bridge.connection_status()["structuredContent"]
            self.assertEqual(info["source"], "desktop")
            self.assertEqual(info["executable"], str(newer))
            self.assertEqual(info["desktopCandidates"], [str(newer), str(older)])
            self.assertTrue(status["executablePresent"])
            self.assertEqual(status["executable"], str(newer))
            self.assertEqual(status["executableSource"], "desktop")
            self.assertEqual(status["configuredExecutable"], str(stale))
            self.assertFalse(status["configuredExecutablePresent"])
            self.assertTrue(status["staleConfiguredExecutable"])

    def test_missing_executable_has_actionable_error(self):
        with TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"LOCALAPPDATA": directory}), patch.object(
                    bridge.shutil, "which", return_value=None):
                os.environ.pop("DSH_BRIDGE_CODEX", None)
                with patch.object(bridge, "run_codex", wraps=bridge.run_codex), \
                        patch.object(bridge, "codex_executable", return_value=None):
                    answer = bridge.run_task("task", reverse=True)
        self.assertTrue(answer["isError"])
        self.assertIn("Codex CLI executable was not found", answer["structuredContent"]["text"])
        self.assertIn("DSH_BRIDGE_CODEX", answer["structuredContent"]["text"])

    def test_codex_failure_includes_bounded_stderr_detail(self):
        failed = SimpleNamespace(
            returncode=1, stdout="",
            stderr="user | secret prompt | ERROR: noise\nWARNING: path\n"
                   "\x1b[31mError: access denied\x1b[0m\n" + "x" * 2000 + "\n",
        )
        with patch.object(bridge, "codex_executable", return_value=r"C:\fake\codex.exe"), patch.object(
                bridge.subprocess, "run", return_value=failed):
            answer = bridge.run_codex("task", None)
        text = answer["structuredContent"]["text"]
        self.assertTrue(answer["isError"])
        self.assertIn("Codex CLI failed (exit 1)", text)
        self.assertIn("Error: access denied", text)
        self.assertNotIn("secret prompt", text)
        self.assertNotIn("\x1b", text)
        self.assertLess(len(text), 1000)
