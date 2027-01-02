# TwinRelay for DeepSeek Harness

This bundle adds native DSH tools for TwinRelay. It complements the existing Codex plugin, which lets Codex delegate back to DSH, so each application can start a read-only task on the other, run linked multi-turn conversations, and inspect those links locally.

## Tools

| Tool | Purpose |
| --- | --- |
| `twinrelay_run_task` | Send one read-only task to Codex and return its final answer. |
| `twinrelay_run_batch` | Run one to three independent Codex tasks concurrently; results keep input order. |
| `twinrelay_compare_answers` | Ask Codex and a separate DSH run the same task, keeping both answers and failures. |
| `twinrelay_relay_message` | Start or continue a linked conversation with Codex or a separate DSH run; returns the ID and workspace for reuse in either app. |
| `twinrelay_conversation_info` | Look up a link by TwinRelay UUID or by a native Codex/DSH session ID stored in the link, or omit `conversation_id` to list links with optional `workspace` filtering. Returns metadata only without a model call. |
| `twinrelay_preview_task` | Validate and preview the destination, workspace, and limits without a model call. |
| `twinrelay_connection_status` | Report `executablePresent`, the resolved `executable`, its `executableSource`, a stale configured path, and Codex Desktop candidates without a model call. |
| `twinrelay_doctor` | Run local checks for Python, Codex discovery, DSH host, data roots, malformed records, missing workspaces, duplicate native sessions, desktop connector, and recent failures without calling a model. |
| `twinrelay_update_conversation` | Change a linked conversation's label or archived flag. Archiving is reversible and never deletes files or native history. |
| `twinrelay_link_conversation` | Adopt an existing Codex native session into a new link after validating local session metadata, workspace, and duplicate occupancy. No model call and no history import. DSH-native adoption is not yet available. |
| `twinrelay_register_data_root` | Explicitly register, relabel, or unregister a TwinRelay data root for `scope="all"` lookup. Unregistering never deletes conversation files. |

Tools appear in new sessions after the bundle is active. Tasks are read-only, use a 100-second timeout each, and cannot delegate through TwinRelay again. A supplied workspace is a starting directory, not a read boundary.

When `Install-TwinRelayDshDesktop.ps1` has enabled the native connector, `twinrelay_relay_message` targeting DSH uses the running DSH Desktop Host and its native conversation. Without it, linked DSH turns use the headless CLI. The connector also lets Pocket mirror completed text turns from linked desktop chats.

Short-lived bridge files go into the current session workspace so Codex can write them inside DSH's sandbox; they are removed after each task. A forcefully terminated task can leave a `dsh-codex-*` or `codex-dsh-*` directory in the workspace, which is safe to delete.

## Requirements and configuration

- DSH 0.4.0-rc.2 or a compatible later 0.4 release.
- Python 3.9 or later.
- A signed-in Codex CLI. Codex is resolved dynamically, so updating or moving the versioned desktop installation does not require editing the bundle.

Defaults work when `python` is on `PATH`; Codex is discovered from a valid configured path, `PATH`, or the newest existing `codex.exe` under `%LOCALAPPDATA%\OpenAI\Codex\bin`. For custom installations, edit the installed bundle's `twinrelay.local.json` or set the plugin row's config:

```yaml
- id: twinrelay-dsh
  config:
    python: C:\Path\To\python.exe
    codex: C:\Path\To\codex.exe
    toolTimeoutMs: 115000
```

`toolTimeoutMs` is the bridge deadline and defaults to 115 seconds. Row config wins over `twinrelay.local.json`. `TWINRELAY_PYTHON` and `DSH_BRIDGE_CODEX` are fallback environment variables. A configured `codex` or `DSH_BRIDGE_CODEX` path is used only while that executable still exists; otherwise the bridge falls back to `PATH` and then the newest valid Codex Desktop version directory. Do not pin an old version directory.

Health and configuration are intentionally separate here: this release exposes `twinrelay_doctor` instead of adding a client panel that would import host-private modules. Edit the plugin row or `twinrelay.local.json` for settings and reload the bundle when those paths change.

After editing `twinrelay.local.json`, disable and re-enable the bundle in **Plugins** (or restart DSH) so its tools reload the paths. Codex version updates are picked up on the next call without reloading.

## Install and remove

From the repository, run `./Install-TwinRelay.ps1` to install both sides, or `./Install-TwinRelayDsh.ps1` to install only this DSH bundle and its sidebar connector. `./Install-TwinRelayCodex.ps1` installs only the Codex plugin. In DSH, another option is **Plugins** > **Add plugin** > local directory `plugins/dsh-twinrelay`. Open a new DSH session after installation.

`./Install-TwinRelay.ps1 -Component Both|Codex|Dsh` exposes the same independent component choices.

## Health, diagnostics, and data roots

- `twinrelay_doctor` is the read-only health entry point for DSH. It reports structured checks and remediation messages without a model request or task/answer content.
- Structured failures use `structuredContent.error = { code, message, retryable, retryHint?, detail? }`. The native tool returns this error object in its `data` field so callers can branch on the code.
- Redacted diagnostics go to `%LOCALAPPDATA%\TwinRelay\logs\bridge.jsonl` (root configurable with `TWINRELAY_STATE_HOME`) and rotate automatically. Set `TWINRELAY_DISABLE_LOG=1` to disable them. Prompts, answers, labels, and workspace paths are never logged.
- The explicit data-root registry lives at `%LOCALAPPDATA%\TwinRelay\data-roots.json`. Use `twinrelay_register_data_root` to add/remove a root, then `twinrelay_conversation_info({ scope: "all" })` to include registered roots. Only the current and explicitly registered roots are scanned.
- `twinrelay_conversation_info` supports `scope: "current" | "all"`, `include_archived`, workspace substring filtering, UUID lookup, and lookup by a native session ID already stored in a link. `twinrelay_update_conversation` changes label or archived state. `twinrelay_link_conversation` reads Codex's local session metadata under `CODEX_HOME` or `~/.codex/sessions`; it does not read task/answer history into the new link.


## Remove

To remove it, open **Plugins**, disable or remove **TwinRelay bridge**, disable or remove any legacy `codex_messenger` MCP server, and run `codex plugin remove deepseek-harness@local-dsh` for the Codex side.

## Data and permissions

TwinRelay is local software. A delegated task and the context Codex reads may be sent to OpenAI and consume the signed-in Codex allowance. `twinrelay_compare_answers` launches two model runs, including a fresh DeepSeek Harness run. `twinrelay_relay_message` shares bounded excerpts from the linked conversation with the selected agent and persists native session IDs under `%LOCALAPPDATA%\TwinRelay\conversations` unless `TWINRELAY_DATA_HOME` overrides the root; both apps must use the same root. `twinrelay_conversation_info` lists or resolves links using metadata only: workspace, label, native session IDs, counts, and timestamps; it never returns stored task or answer text. A standalone native session that was not linked is reported as not found. Preview, conversation info, and status make no model requests. Turning this bundle off removes its eleven tools but leaves the separate Codex plugin in place. `twinrelay_doctor` is read-only; `twinrelay_register_data_root` changes only the local root registry, and `twinrelay_update_conversation` changes only the link record's label/archived metadata. `twinrelay_link_conversation` reads only the first Codex session metadata line to validate the session workspace and never copies conversation history. Logs are redacted and can be disabled with `TWINRELAY_DISABLE_LOG=1`.

## Files and development

- `index.js` registers the eleven tools and invokes the bundled bridge.
- `server/dsh_mcp.py` is the local bridge used by this bundle and by the Codex plugin.
- `locale/` supplies the DSH Plugins page title and description; the package README is the detail page fallback.
- `icon.svg` is the shared project artwork.

The bundled bridge must match the Codex plugin's bridge byte-for-byte. After editing the Codex copy, copy it into this bundle before running tests.

Run `./scripts/ci.ps1` (or `python -m unittest discover -s tests`, `node --test tests/test_dsh_plugin.mjs`, and `python scripts/package_release.py --output build/release`) from the repository root after changing this bundle. The local Windows CI runner executes the same Python, Node, installer, version, and packaging checks.

## License

TwinRelay and this DSH bundle are provided under the [NANCL 2.0 — Noncommercial Attribution and No-Claude License](LICENSE.md) (revised 2027-01-02). Personal, research and other noncommercial use is permitted with attribution to zedeo7; commercial use and derivative works are not licensed; covered material may not be used with Claude AI directly or indirectly. The license states its basis in PRC law and relevant international treaties and permits free use of Cantong Cipher and other lawful encryption means when necessary to protect its rights. The full bilingual text is in [`LICENSE.md`](LICENSE.md); the Chinese text controls in case of ambiguity.
