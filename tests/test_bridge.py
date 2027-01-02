import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
server = root / "plugins/deepseek-harness/server/dsh_mcp.py"
native_server = root / "plugins/dsh-twinrelay/server/dsh_mcp.py"
spec = importlib.util.spec_from_file_location("twinrelay", server)
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


class RelayTests(unittest.TestCase):
    def test_preview_does_not_send_or_return_prompt(self):
        with patch.object(bridge.subprocess, "run", side_effect=AssertionError):
            response = bridge.preview_task("example task", label="preview")
        self.assertEqual(response["structuredContent"]["modelRequests"], 0)
        self.assertNotIn("example task", response["content"][0]["text"])

    @unittest.skipUnless(os.name == "nt", "Desktop CLI discovery uses Windows install paths")
    def test_windows_desktop_codex_is_found_without_path(self):
        with TemporaryDirectory() as directory, patch.dict(os.environ, {"LOCALAPPDATA": directory}):
            os.environ.pop("DSH_BRIDGE_CODEX", None)
            candidate = Path(directory) / "OpenAI/Codex/bin/current/codex.exe"
            candidate.parent.mkdir(parents=True)
            candidate.touch()
            with patch.object(bridge.shutil, "which", return_value=None):
                self.assertEqual(bridge.codex_executable(), str(candidate))
                with patch.object(bridge, "REVERSE", True):
                    self.assertTrue(bridge.connection_status()["structuredContent"]["executablePresent"])

    @unittest.skipUnless(os.name == "nt", "Desktop CLI discovery uses Windows install paths")
    def test_stale_desktop_path_falls_back_to_installed_codex(self):
        with TemporaryDirectory() as directory, patch.dict(os.environ, {
            "LOCALAPPDATA": directory,
            "DSH_BRIDGE_CODEX": str(Path(directory) / "old/codex.exe"),
        }):
            candidate = Path(directory) / "OpenAI/Codex/bin/current/codex.exe"
            candidate.parent.mkdir(parents=True)
            candidate.touch()
            with patch.object(bridge.shutil, "which", return_value=None):
                self.assertEqual(bridge.codex_executable(), str(candidate))

    @unittest.skipUnless(os.name == "nt", "Sidebar locking uses Windows byte-range locks")
    def test_codex_title_is_set_even_if_sidebar_sections_are_unavailable(self):
        with TemporaryDirectory() as directory, patch.dict(os.environ, {"TWINRELAY_DATA_HOME": directory}):
            bridge.data_root().mkdir()
            with patch.object(bridge, "codex_executable", return_value="codex"), patch.object(
                bridge, "codex_app_request", side_effect=[{}, None]
            ) as request:
                self.assertFalse(bridge.show_codex_thread("thread-id", "Pocket title"))
            self.assertEqual(request.call_args_list[0].args,
                             ("codex", "thread/name/set", {"threadId": "thread-id", "name": "Pocket title"}))
            self.assertEqual(request.call_args_list[1].args[1], "threadSection/list")

    def test_desktop_link_accepts_only_a_thread_uuid(self):
        self.assertIsNone(bridge.codex_thread_link("https://example.com"))
        self.assertEqual(bridge.codex_thread_link("01a2c388-6dba-7ae0-96c8-4a823f4509dc"),
                         "codex://threads/01a2c388-6dba-7ae0-96c8-4a823f4509dc")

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
        self.assertTrue({
            "preview_task", "compare_answers", "relay_message", "conversation_info",
            "doctor", "update_conversation", "link_conversation", "register_data_root",
        } <= {tool["name"] for tool in tools})

    def test_single_call_json_roundtrip_does_not_return_prompt(self):
        payload = json.dumps({
            "name": "preview_task",
            "arguments": {"task": "private task", "label": "preview"},
        })
        env = {key: value for key, value in os.environ.items() if key != "DSH_CODEX_DELEGATED"}
        run = subprocess.run(
            [sys.executable, str(server), "--to-codex", "--call"],
            input=payload, capture_output=True, encoding="utf-8", timeout=20, env=env,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        response = json.loads(run.stdout)
        self.assertFalse(response["isError"])
        self.assertEqual(response["structuredContent"]["modelRequests"], 0)
        self.assertNotIn("private task", response["content"][0]["text"])

    def test_single_call_rejects_malformed_input(self):
        run = subprocess.run(
            [sys.executable, str(server), "--call"],
            input="not json", capture_output=True, encoding="utf-8", timeout=20,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue(json.loads(run.stdout)["isError"])

    def test_single_call_reaches_conversation_lookup(self):
        payload = json.dumps({
            "name": "conversation_info",
            "arguments": {"conversation_id": "00000000-0000-0000-0000-000000000000"},
        })
        with TemporaryDirectory() as data_home:
            env = {**os.environ, "TWINRELAY_DATA_HOME": data_home}
            env.pop("DSH_CODEX_DELEGATED", None)
            run = subprocess.run(
                [sys.executable, str(server), "--call"],
                input=payload, capture_output=True, encoding="utf-8", timeout=20, env=env,
            )
        self.assertEqual(run.returncode, 0, run.stderr)
        response = json.loads(run.stdout)
        self.assertTrue(response["isError"])
        self.assertIn("Conversation not found", response["structuredContent"]["text"])

    def test_writable_temp_root_keeps_codex_workdir_inside_workspace(self):
        seen = []

        def fail_run(*args, **kwargs):
            seen.append(Path(kwargs["cwd"]))
            raise OSError("stop after checking cwd")

        with TemporaryDirectory() as root, patch.dict(os.environ, {"TWINRELAY_TMP": root}), \
                patch.object(bridge, "codex_executable", return_value=sys.executable), \
                patch.object(bridge.subprocess, "run", side_effect=fail_run):
            response = bridge.run_codex("task", None)
        self.assertTrue(response["isError"])
        self.assertEqual(seen[0].parent, Path(root))

    def test_dsh_bundle_contains_the_same_bridge(self):
        self.assertEqual(server.read_bytes(), native_server.read_bytes())

    def test_dsh_bundle_manifest_and_display_resources(self):
        bundle = root / "plugins/dsh-twinrelay"
        manifest = json.loads((bundle / "package.json").read_text(encoding="utf-8"))
        codex_manifest = json.loads(
            (root / "plugins/deepseek-harness/plugin.json").read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["version"], bridge.VERSION)
        self.assertEqual(codex_manifest["version"], bridge.VERSION)
        self.assertEqual(manifest["dsh"]["bundle"]["patch"], "./cordis.patch.yml")
        self.assertTrue((bundle / "cordis.patch.yml").is_file())
        for language in ("en", "zh"):
            locale = json.loads((bundle / f"locale/{language}.json").read_text(encoding="utf-8"))
            self.assertTrue(locale["meta"]["title"])
            self.assertTrue(locale["meta"]["description"])
        self.assertLess((bundle / "icon.svg").stat().st_size, 256 * 1024)

    def test_codex_remote_search_uses_the_native_name_and_never_guesses(self):
        thread_id = "01a2c388-6dba-7ae0-96c8-4a823f4509dc"
        record = {"sessions": {"codex": thread_id}, "label": "old Pocket draft"}
        with patch.object(bridge, "read_codex_thread", return_value={"name": "Current native title"}) as read:
            self.assertEqual(bridge.codex_remote_search_name(record), "Current native title")
            self.assertEqual(read.call_args.args[1], thread_id)
        with patch.object(bridge, "read_codex_thread", return_value={}):
            self.assertIsNone(bridge.codex_remote_search_name(record))
