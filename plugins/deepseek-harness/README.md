# TwinRelay for Codex

This plugin connects Codex to TwinRelay for two-way, read-only delegation with DeepSeek Harness (DSH). The Codex plugin supplies MCP tools that call DSH or manage TwinRelay links, while the separate native DSH bundle supplies the matching `twinrelay_*` tools. Both plugins ship the same bridge and use the same data root, so conversations and diagnostics interoperate.

## Tools

| Tool | Purpose |
| --- | --- |
| `run_task` | Send one read-only task to DSH. |
| `run_batch` | Run up to three independent tasks concurrently. |
| `compare_answers` | Ask Codex and a separate DSH run for independent answers. |
| `relay_message` | Start or continue a linked conversation with DSH. |
| `conversation_info` | Inspect by TwinRelay UUID or native session ID, or list links with `scope` set to `current` or `all`, workspace filtering, and optional archived links. |
| `preview_task` | Validate limits and target without a model call. |
| `connection_status` | Check local executable discovery and stale pins. |
| `doctor` | Run local Python, Codex, DSH host, data-root, record, connector, and recent-failure checks without a model call. |
| `update_conversation` | Change a link's label or reversible archived state. |
| `link_conversation` | Adopt an existing Codex native session after validating local session metadata, workspace, and duplicates; no history is copied and no model is called. |
| `register_data_root` | Explicitly register, relabel, or unregister a data root for `scope: "all"`. |

## Install or upgrade

From the repository or extracted release:

```powershell
# Codex side only
.\Install-TwinRelayCodex.ps1

# Both sides
.\Install-TwinRelay.ps1
```

Manual Codex installation:

```powershell
codex plugin marketplace add .
codex plugin add deepseek-harness@local-dsh
```

Open a new Codex session after installing or upgrading. The DSH side can be installed independently with `./Install-TwinRelayDsh.ps1` or **Plugins** > **Add plugin** in DSH.

## Configuration

`mcp.json` starts `server/dsh_mcp.py` with the local Python on `PATH`. The bridge auto-discovers Codex Desktop's versioned `codex.exe` when `codex.exe` is not on `PATH`; a stale `DSH_BRIDGE_CODEX` or local config pin is skipped. For a custom DSH installation, set `TWINRELAY_DSH_HOME`; the default is `%LOCALAPPDATA%\Programs\DeepSeek Harness`.

`doctor` is the health entry point. Failures returned by `run_task` and `relay_message` include `structuredContent.error` with `code`, `retryable`, an optional `retryHint`, and a redacted `detail`.

## Data and permissions

TwinRelay records links under `%LOCALAPPDATA%\TwinRelay\conversations` or the shared `TWINRELAY_DATA_HOME`. An explicit registry at `%LOCALAPPDATA%\TwinRelay\data-roots.json` controls which extra roots `scope: "all"` reads. `link_conversation` first supports `target: "codex"`: it reads the first Codex session metadata line under `CODEX_HOME` or `~/.codex/sessions` to verify the native session ID and workspace, then creates a link with empty turn history. DSH native-session adoption returns `unsupported_target` in this release.

Redacted diagnostic logs are written to `%LOCALAPPDATA%\TwinRelay\logs\bridge.jsonl` and rotate automatically. Set `TWINRELAY_DISABLE_LOG=1` to disable them. Task prompts, answers, labels, and workspace paths are not logged. Delegated tasks and linked turns may be sent to the target model provider and use its allowance.

## Development

From the repository root run `./scripts/ci.ps1` (or `python -m unittest discover -s tests`, `node --test tests/test_dsh_plugin.mjs`, and `python scripts/package_release.py --output build/release`). The local Windows CI runner executes the same Python, Node, installer, version, and packaging checks.

## License

TwinRelay and this Codex plugin are provided under the [NANCL 2.0 — Noncommercial Attribution and No-Claude License](LICENSE.md) (revised 2027-01-02). See [`LICENSE.md`](LICENSE.md); the Chinese text controls in case of ambiguity.
