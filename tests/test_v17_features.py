import importlib.util
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
server = ROOT / "plugins/dsh-twinrelay/server/dsh_mcp.py"
spec = importlib.util.spec_from_file_location("twinrelay_v17", server)
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


def write_record(data_home, conversation_id, workspace, label, sessions, *, archived=False, turns=None):
    directory = Path(data_home) / "conversations" / conversation_id
    directory.mkdir(parents=True, exist_ok=True)
    state = {
        "schemaVersion": 1, "conversationId": conversation_id, "workspace": str(workspace),
        "label": label, "sessions": sessions, "turns": turns or [], "turnCount": len(turns or []),
        "archived": archived,
    }
    (directory / "conversation.json").write_text(json.dumps(state), encoding="utf-8")


class RegistryAndManagementTests(unittest.TestCase):
    def test_multi_root_registry_scope_listing_and_unregister(self):
        first = "00000000-0000-4000-8000-000000000101"
        second = "00000000-0000-4000-8000-000000000102"
        with TemporaryDirectory() as directory:
            root = Path(directory)
            state_home, primary, secondary = root / "state", root / "primary", root / "secondary"
            workspace_one, workspace_two = root / "S2R+", root / "Quick Project"
            workspace_one.mkdir(); workspace_two.mkdir()
            write_record(primary, first, workspace_one, "primary", {"deepseek-harness": "session-primary"})
            write_record(secondary, second, workspace_two, "secondary", {"codex": "11111111-1111-4111-8111-111111111111"})
            env = {"TWINRELAY_STATE_HOME": str(state_home), "TWINRELAY_DATA_HOME": str(primary),
                   "TWINRELAY_DISABLE_LOG": "1"}
            with patch.dict(os.environ, env):
                before = bridge.conversation_info(scope="all")["structuredContent"]
                self.assertEqual(before["total"], 1)
                registered = bridge.register_data_root(str(secondary), "quick")["structuredContent"]
                self.assertTrue(registered["registered"])
                listing = bridge.conversation_info(scope="all")["structuredContent"]
                self.assertEqual(listing["total"], 2)
                self.assertEqual(len(listing["roots"]), 2)
                by_id = {item["conversationId"]: item for item in listing["conversations"]}
                self.assertEqual(Path(by_id[second]["dataRoot"]).resolve(), (secondary / "conversations").resolve())
                filtered = bridge.conversation_info(workspace="s2r+", scope="all")["structuredContent"]
                self.assertEqual([item["conversationId"] for item in filtered["conversations"]], [first])
                current = bridge.conversation_info(second)
                self.assertTrue(current["isError"])
                self.assertEqual(current["structuredContent"]["error"]["code"], "conversation_not_found")
                direct = bridge.conversation_info(second, scope="all")["structuredContent"]
                self.assertEqual(direct["label"], "secondary")
                alias = bridge.conversation_info("11111111-1111-4111-8111-111111111111", scope="all")
                self.assertEqual(alias["structuredContent"]["conversationId"], second)
                removed = bridge.register_data_root(str(secondary), remove=True)["structuredContent"]
                self.assertTrue(removed["removed"])
                self.assertTrue((secondary / "conversations" / second / "conversation.json").is_file())
                self.assertEqual(bridge.conversation_info(scope="all")["structuredContent"]["total"], 1)

    def test_update_label_archive_and_restore(self):
        conversation_id = "00000000-0000-4000-8000-000000000103"
        with TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = root / "work"; workspace.mkdir()
            primary = root / "data"
            write_record(primary, conversation_id, workspace, "old", {})
            env = {"TWINRELAY_STATE_HOME": str(root / "state"), "TWINRELAY_DATA_HOME": str(primary),
                   "TWINRELAY_DISABLE_LOG": "1"}
            with patch.dict(os.environ, env):
                updated = bridge.update_conversation(conversation_id, label="new", archived=True)["structuredContent"]
                self.assertEqual(updated["label"], "new")
                self.assertTrue(updated["archived"])
                self.assertEqual(len(bridge.conversation_info()["structuredContent"]["conversations"]), 0)
                with_archived = bridge.conversation_info(include_archived=True)["structuredContent"]
                self.assertEqual(len(with_archived["conversations"]), 1)
                self.assertEqual(len(bridge.conversation_info(conversation_id)["structuredContent"]["recentTurns"]), 0)
                restored = bridge.update_conversation(conversation_id, label="", archived=False)["structuredContent"]
                self.assertIsNone(restored["label"])
                self.assertFalse(restored["archived"])
                self.assertEqual(bridge.conversation_info()["structuredContent"]["total"], 1)

    def test_link_existing_codex_session_validates_workspace_and_duplicate(self):
        session_id = "22222222-2222-4222-8222-222222222222"
        with TemporaryDirectory() as directory:
            root = Path(directory)
            codex_home, workspace, wrong_workspace = root / "codex", root / "project", root / "other"
            workspace.mkdir(); wrong_workspace.mkdir()
            session_file = codex_home / "sessions" / "2027" / "01" / "01" / f"rollout-test-{session_id}.jsonl"
            session_file.parent.mkdir(parents=True)
            session_file.write_text(json.dumps({
                "type": "session_meta",
                "payload": {"id": session_id, "session_id": session_id, "cwd": str(workspace),
                            "runtime_workspace_roots": [str(workspace)], "originator": "Codex Desktop"},
            }) + "\n", encoding="utf-8")
            env = {"TWINRELAY_STATE_HOME": str(root / "state"), "TWINRELAY_DATA_HOME": str(root / "data"),
                   "CODEX_HOME": str(codex_home), "TWINRELAY_DISABLE_LOG": "1"}
            with patch.dict(os.environ, env):
                linked = bridge.link_conversation("codex", session_id, str(workspace), "adopted")
                self.assertFalse(linked["isError"], linked["structuredContent"])
                data = linked["structuredContent"]
                self.assertTrue(data["imported"])
                self.assertTrue(data["linkedWithoutHistoryImport"])
                self.assertEqual(data["sessions"], {"codex": session_id})
                self.assertEqual(data["turnCount"], 0)
                self.assertEqual(Path(data["dataRoot"]).resolve(), (root / "data" / "conversations").resolve())
                duplicate = bridge.link_conversation("codex", session_id, str(workspace))
                self.assertTrue(duplicate["isError"])
                self.assertEqual(duplicate["structuredContent"]["error"]["code"], "session_already_linked")
                mismatch = bridge.link_conversation("codex", session_id, str(wrong_workspace))
                self.assertEqual(mismatch["structuredContent"]["error"]["code"], "workspace_mismatch")
                missing = bridge.link_conversation("codex", "33333333-3333-4333-8333-333333333333", str(workspace))
                self.assertEqual(missing["structuredContent"]["error"]["code"], "native_session_not_found")
                dsh = bridge.link_conversation("deepseek-harness", session_id, str(workspace))
                self.assertEqual(dsh["structuredContent"]["error"]["code"], "unsupported_target")
                all_links = bridge.conversation_info(scope="all")["structuredContent"]
                self.assertEqual(all_links["total"], 1)
                self.assertEqual(len(all_links["roots"]), 1)

    def test_doctor_reports_malformed_records_duplicates_and_stale_codex(self):
        first = "00000000-0000-4000-8000-000000000111"
        second = "00000000-0000-4000-8000-000000000112"
        with TemporaryDirectory() as directory:
            root = Path(directory)
            data_home, state_home, workspace = root / "data", root / "state", root / "work"
            workspace.mkdir()
            write_record(data_home, first, workspace, "one", {"deepseek-harness": "shared-session"})
            write_record(data_home, second, workspace, "two", {"deepseek-harness": "shared-session"})
            (data_home / "conversations" / "broken").mkdir()
            dsh_home = root / "dsh"
            (dsh_home / "resources").mkdir(parents=True)
            (dsh_home / "DeepSeek Harness.exe").write_bytes(b"")
            (dsh_home / "resources" / "app.asar").write_bytes(b"")
            fake_codex = root / "codex.exe"; fake_codex.write_bytes(b"")
            discovery = {"executable": str(fake_codex), "source": "desktop", "configured": str(root / "old" / "codex.exe"),
                         "configuredPresent": False, "desktopCandidates": [str(fake_codex)]}
            env = {"TWINRELAY_STATE_HOME": str(state_home), "TWINRELAY_DATA_HOME": str(data_home),
                   "TWINRELAY_DISABLE_LOG": "1"}
            with patch.dict(os.environ, env), patch.object(bridge, "APP", dsh_home), \
                    patch.object(bridge, "codex_discovery", return_value=discovery), \
                    patch.object(bridge, "dsh_desktop_endpoint", return_value=None):
                report = bridge.doctor()["structuredContent"]
            checks = {item["id"]: item for item in report["checks"]}
            self.assertTrue(report["ok"])
            self.assertEqual(checks["codex_config"]["status"], "warn")
            self.assertEqual(checks["codex"]["status"], "pass")
            self.assertEqual(checks["python"]["status"], "pass")
            self.assertIn("invalidRecords", checks["data_root_1"])
            self.assertEqual(len(checks["data_root_1"]["invalidRecords"]), 1)
            self.assertEqual(checks["diagnostics_log"]["status"], "info")
            self.assertEqual(checks["native_session_uniqueness"]["status"], "warn")
            self.assertEqual(len(checks["native_session_uniqueness"]["duplicates"]), 1)

    def test_redacted_log_records_outcomes_without_prompts(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            env = {"TWINRELAY_STATE_HOME": str(root / "state"), "TWINRELAY_DATA_HOME": str(root / "data")}
            with patch.dict(os.environ, env):
                os.environ.pop("TWINRELAY_DISABLE_LOG", None)
                bridge.respond({"method": "tools/call", "params": {
                    "name": "preview_task", "arguments": {"task": "secret prompt text", "label": "private label"}}})
                bridge.respond({"method": "tools/call", "params": {
                    "name": "conversation_info", "arguments": {"conversation_id": "00000000-0000-4000-8000-000000000999"}}})
                lines = bridge.log_path().read_text(encoding="utf-8").splitlines()
                raw = "\n".join(lines)
                self.assertIn("preview_task", raw)
                self.assertIn("conversation_not_found", raw)
                self.assertNotIn("secret prompt text", raw)
                self.assertNotIn("private label", raw)
                entries = [json.loads(line) for line in lines]
                self.assertEqual(entries[0]["tool"], "preview_task")
                self.assertEqual(entries[1]["outcome"], "error")
                self.assertEqual(entries[1]["errorCode"], "conversation_not_found")

    def test_codex_failure_classifier_and_retry_hint(self):
        self.assertEqual(bridge.classify_codex_failure("ERROR: You've hit your usage limit. Try again at 6:55 PM.")[0],
                         "codex_usage_limit")
        self.assertEqual(bridge.codex_retry_hint("Try again at 6:55 PM."), "6:55 PM")
        self.assertEqual(bridge.classify_codex_failure("ERROR: Not logged in.")[0], "codex_auth")
        self.assertEqual(bridge.classify_codex_failure("Access is denied. (os error 5)")[0], "sandbox_denied")
        self.assertEqual(bridge.classify_codex_failure("thread already has an active writer")[0], "thread_busy")
