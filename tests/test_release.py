import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("twinrelay_release", ROOT / "scripts/package_release.py")
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class ReleasePackagingTests(unittest.TestCase):
    def test_versions_and_bridge_mirror_are_consistent(self):
        version = release.validate_release(ROOT)
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")

    def test_tag_must_match_manifest_version(self):
        with self.assertRaisesRegex(ValueError, "does not match"):
            release.validate_release(ROOT, "v0.0.0")

    def test_zip_contains_both_plugins_and_no_local_state(self):
        with TemporaryDirectory() as directory:
            built = release.build_release(directory)
            archive = Path(built["archive"])
            self.assertTrue(archive.is_file())
            self.assertIn(built["sha256"], (Path(directory) / "SHA256SUMS.txt").read_text(encoding="utf-8"))
            with ZipFile(archive) as bundle:
                names = set(bundle.namelist())
            prefix = f"twinrelay-{built['version']}"
            self.assertIn(prefix + "/Install-TwinRelay.ps1", names)
            self.assertIn(prefix + "/Install-TwinRelayCodex.ps1", names)
            self.assertIn(prefix + "/Install-TwinRelayDsh.ps1", names)
            self.assertIn(prefix + "/plugins/dsh-twinrelay/index.js", names)
            self.assertIn(prefix + "/plugins/deepseek-harness/plugin.json", names)
            self.assertIn(prefix + "/plugins/deepseek-harness/server/dsh_mcp.py", names)
            self.assertIn(prefix + "/.agents/plugins/marketplace.json", names)
            self.assertNotIn(prefix + "/plugins/dsh-twinrelay/twinrelay.local.json", names)
            self.assertFalse(any("__pycache__" in name or name.endswith(".pyc") for name in names))
