#!/usr/bin/env python3
"""Validate TwinRelay versions and build the installable Windows ZIP."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def read_versions(root=ROOT):
    dsh = json.loads((root / "plugins/dsh-twinrelay/package.json").read_text(encoding="utf-8"))
    codex = json.loads((root / "plugins/deepseek-harness/plugin.json").read_text(encoding="utf-8"))
    bridge = (root / "plugins/dsh-twinrelay/server/dsh_mcp.py").read_text(encoding="utf-8")
    match = re.search(r'^VERSION = "([^"]+)"$', bridge, re.MULTILINE)
    if not match:
        raise ValueError("TwinRelay bridge VERSION declaration is missing")
    versions = {"dsh": dsh["version"], "codex": codex["version"], "bridge": match.group(1)}
    if len(set(versions.values())) != 1:
        raise ValueError("TwinRelay versions differ: " + json.dumps(versions, sort_keys=True))
    return versions["dsh"]


def validate_release(root=ROOT, tag=None):
    version = read_versions(root)
    if tag and tag.lstrip("v") != version:
        raise ValueError(f"Tag {tag!r} does not match TwinRelay version {version!r}")
    dsh_bridge = (root / "plugins/dsh-twinrelay/server/dsh_mcp.py").read_bytes()
    codex_bridge = (root / "plugins/deepseek-harness/server/dsh_mcp.py").read_bytes()
    if dsh_bridge != codex_bridge:
        raise ValueError("The DSH and Codex plugin bridges are not identical")
    changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    if not re.search(rf"^# TwinRelay {re.escape(version)}(?:\s|$)", changelog, re.MULTILINE):
        raise ValueError(f"CHANGELOG.md has no TwinRelay {version} section")
    return version


def release_files(root=ROOT):
    files = []
    fixed = [
        "README.md", "CHANGELOG.md", "LICENSE.md", "PHONE-TEST.md",
        "Start-TwinRelayPocket.ps1", ".agents/plugins/marketplace.json",
    ]
    fixed += sorted(path.name for path in root.glob("Install-TwinRelay*.ps1"))
    files.extend(root / name for name in fixed)
    for plugin in ("plugins/dsh-twinrelay", "plugins/deepseek-harness"):
        for path in sorted((root / plugin).rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            if "__pycache__/" in rel or rel.endswith((".pyc", ".pyo")):
                continue
            if rel == "plugins/dsh-twinrelay/twinrelay.local.json":
                continue
            files.append(path)
    missing = [str(path) for path in files if not path.is_file()]
    if missing:
        raise FileNotFoundError("Release inputs are missing: " + ", ".join(missing))
    return files


def build_release(output_dir, root=ROOT, tag=None):
    version = validate_release(root, tag)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    archive = output / f"TwinRelay-{version}-windows.zip"
    staged = archive.with_suffix(".zip.tmp")
    prefix = f"twinrelay-{version}"
    with ZipFile(staged, "w", ZIP_DEFLATED, compresslevel=9) as bundle:
        for path in release_files(root):
            rel = path.relative_to(root).as_posix()
            bundle.write(path, f"{prefix}/{rel}")
    staged.replace(archive)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    checksums = output / "SHA256SUMS.txt"
    with checksums.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(f"{digest}  {archive.name}\n")
    return {"version": version, "archive": str(archive), "sha256": digest, "bytes": archive.stat().st_size}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=str(ROOT / "build/release"))
    parser.add_argument("--tag", help="Expected release tag, for example v1.7.0")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args(argv)
    try:
        version = validate_release(ROOT, args.tag)
        if args.verify_only:
            print(f"TwinRelay {version}: manifests, bridges, changelog, and tag are consistent")
            return 0
        built = build_release(args.output, ROOT, args.tag)
    except (OSError, ValueError, KeyError) as error:
        print(f"release validation failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(built, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
