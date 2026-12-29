import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import UUID, uuid4

SERVER = Path(__file__).resolve().parents[1] / "plugins/deepseek-harness/server"
sys.path.insert(0, str(SERVER))
try:
    spec = importlib.util.spec_from_file_location("twinrelay_pocket", SERVER / "pocket.py")
    pocket = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pocket)
finally:
    sys.path.remove(str(SERVER))


class PocketCatalogTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.conversations = self.root / "conversations"
        self.conversations.mkdir()
        self.workspace = self.root / "selected"
        self.workspace.mkdir()
        self.addCleanup(patch.stopall)
        patch.object(pocket, "PROJECT_DIR", self.workspace, create=True).start()
        patch.object(pocket, "data_root", return_value=self.conversations).start()
        patch.object(pocket, "conversation_dir",
                     side_effect=lambda identity: self.conversations / str(UUID(identity))).start()

    def make_conversation(self, workspace=None, codex=None):
        identity = str(uuid4())
        directory = self.conversations / identity
        directory.mkdir()
        if workspace is None:
            workspace = directory / "workspace"
            workspace.mkdir()
        record = {
            "conversationId": identity, "workspace": str(workspace), "turnCount": 1,
            "sessions": {"codex": codex} if codex else {},
            "turns": [{"task": "Review release", "target": "codex", "answer": "Done", "at": "2026-01-01"}],
        }
        (directory / "conversation.json").write_text(json.dumps(record), encoding="utf-8")
        return identity

    def test_catalog_only_lists_selected_workspace_by_default(self):
        selected = self.make_conversation(self.workspace)
        managed = self.make_conversation()
        other = self.make_conversation(self.root / "unshared")
        self.assertEqual([row["id"] for row in pocket.catalog()], [selected])
        self.assertIsNone(pocket.record_for(other))
        self.assertIsNone(pocket.record_for(managed))
        with patch.object(pocket, "INCLUDE_MANAGED", True):
            self.assertEqual({row["id"] for row in pocket.catalog()}, {selected, managed})
            self.assertIsNone(pocket.record_for(other))

    def test_catalog_reads_current_persisted_state_and_native_link(self):
        identity = self.make_conversation(self.workspace, str(uuid4()))
        record = pocket.record_for(identity)
        row = pocket.public_record(record)
        self.assertEqual(row["title"], "Review release")
        self.assertNotIn("turns", row)
        self.assertTrue(row["codexLink"].startswith("codex://threads/"))
        self.assertEqual(pocket.record_for(identity)["turns"][0]["answer"], "Done")

    def test_invalid_id_cannot_be_used_as_path(self):
        self.assertIsNone(pocket.record_for("../../private"))

    def test_native_web_link_accepts_clean_local_and_protected_https_origins(self):
        self.assertEqual(pocket.native_web_url("http://127.0.0.1:3080"), "http://127.0.0.1:3080/")
        self.assertEqual(pocket.native_web_url("http://192.168.1.44:3080/"), "http://192.168.1.44:3080/")
        self.assertEqual(pocket.native_web_url("https://dsh.example.org/ui/", public_pocket=True),
                         "https://dsh.example.org/ui/")

    def test_native_web_link_does_not_forward_credentials_or_insecure_public_origins(self):
        invalid = (
            "http://127.0.0.1:3080/?token=test-token",
            "http://user:password@127.0.0.1/",
            "http://127.0.0.1:99999/",
            "http://192.168.1.9/#token",
            "http://public.example.org/",
            "javascript:alert(1)",
        )
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(ValueError):
                pocket.native_web_url(value)
        with self.assertRaises(ValueError):
            pocket.native_web_url("http://192.168.1.9:3080/", public_pocket=True)

    def test_project_picker_deduplicates_resolved_folders_and_does_not_publish_paths(self):
        second = self.root / "secondary"
        second.mkdir()
        allowed = pocket.configure_projects(self.workspace, [self.workspace / ".", second])
        with patch.object(pocket, "PROJECTS", allowed):
            first_key, first_path = pocket.project_directory()
            second_key, second_path = pocket.project_directory(pocket.project_key(second))
            self.assertEqual((first_path, second_path), (self.workspace, second))
            self.assertNotEqual(first_key, second_key)
            self.assertEqual(pocket.project_options(), [
                {"id": first_key, "name": "selected"}, {"id": second_key, "name": "secondary"},
            ])
            for invalid in (str(second), "..", [], ""):
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    pocket.project_directory(invalid)

    def test_switching_project_scopes_existing_conversations_and_managed_folders(self):
        second = self.root / "secondary"
        second.mkdir()
        first_id = self.make_conversation(self.workspace)
        second_id = self.make_conversation(second)
        managed_id = self.make_conversation()
        with patch.object(pocket, "INCLUDE_MANAGED", True):
            self.assertEqual({row["id"] for row in pocket.catalog(self.workspace)}, {first_id, managed_id})
            self.assertEqual([row["id"] for row in pocket.catalog(second)], [second_id])
            self.assertIsNone(pocket.record_for(first_id, second))
            self.assertIsNone(pocket.record_for(managed_id, second))
            self.assertEqual(pocket.record_for(second_id, second)["workspace"], str(second))
