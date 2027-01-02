# TwinRelay for DeepSeek Harness

This bundle adds native DSH tools for TwinRelay. It complements the existing Codex plugin, which lets Codex delegate back to DSH, so each application can start a read-only task on the other, run linked multi-turn conversations, and inspect those links locally.

## Tools

| Tool | Purpose |
| --- | --- |
| `twinrelay_run_task` | Send one read-only task to Codex and return its final answer. |
| `twinrelay_run_batch` | Run one to three independent Codex tasks concurrently; results keep input order. |
| `twinrelay_compare_answers` | Ask Codex and a separate DSH run the same task, keeping both answers and failures. |
| `twinrelay_relay_message` | Start or continue a linked conversation with Codex or a separate DSH run; returns the ID and workspace for reuse in either app. |
| `twinrelay_conversation_info` | Look up a linked conversation's workspace, native session IDs, turn count, and recent turn times without a model call. |
| `twinrelay_preview_task` | Validate and preview the destination, workspace, and limits without a model call. |
| `twinrelay_connection_status` | Report whether the Codex executable can be found, without a model call. |

Tools appear in new sessions after the bundle is active. Tasks are read-only, use a 100-second timeout each, and cannot delegate through TwinRelay again. A supplied workspace is a starting directory, not a read boundary.

When `Install-TwinRelayDshDesktop.ps1` has enabled the native connector, `twinrelay_relay_message` targeting DSH uses the running DSH Desktop Host and its native conversation. Without it, linked DSH turns use the headless CLI. The connector also lets Pocket mirror completed text turns from linked desktop chats.

Short-lived bridge files go into the current session workspace so Codex can write them inside DSH's sandbox; they are removed after each task. A forcefully terminated task can leave a `dsh-codex-*` or `codex-dsh-*` directory in the workspace, which is safe to delete.

## Requirements and configuration

- DSH 0.4.0-rc.2 or a compatible later 0.4 release.
- Python 3.9 or later.
- A signed-in Codex CLI. On Windows, the bridge also discovers the desktop-bundled CLI when `codex.exe` is not on `PATH`.

Defaults work when `python` and `codex.exe` are on `PATH`. For custom installations, edit the installed bundle's `twinrelay.local.json` or set the plugin row's config:

```yaml
- id: twinrelay-dsh
  config:
    python: C:\Path\To\python.exe
    codex: C:\Path\To\codex.exe
    toolTimeoutMs: 115000
```

`toolTimeoutMs` is the bridge deadline and defaults to 115 seconds. When both files exist, row config wins over `twinrelay.local.json`. `TWINRELAY_PYTHON` and `DSH_BRIDGE_CODEX` are fallback environment variables.

After editing `twinrelay.local.json`, disable and re-enable the bundle in **Plugins** (or restart DSH) so its tools reload the paths.

## Install and remove

From the repository, run `./Install-TwinRelay.ps1`; it installs the Codex plugin and this DSH bundle. In DSH, another option is **Plugins** > **Add plugin** > local directory `plugins/dsh-twinrelay`. Open a new DSH session after installation.

To remove it, open **Plugins**, disable or remove **TwinRelay bridge**, remove the `codex_messenger` MCP server if it was configured from the older instructions, and run `codex plugin remove deepseek-harness@local-dsh` for the Codex side.

## Data and permissions

TwinRelay is local software. A delegated task and the context Codex reads may be sent to OpenAI and consume the signed-in Codex allowance. `twinrelay_compare_answers` launches two model runs, including a fresh DeepSeek Harness run. `twinrelay_relay_message` shares bounded excerpts from the linked conversation with the selected agent and persists native session IDs under `%LOCALAPPDATA%\TwinRelay\conversations` unless `TWINRELAY_DATA_HOME` overrides the root; both apps must use the same root. Preview, conversation info, and status make no model requests. Turning this bundle off removes its seven tools but leaves the separate Codex plugin in place.

## Files and development

- `index.js` registers the seven tools and invokes the bundled bridge.
- `server/dsh_mcp.py` is the local bridge used by this bundle and by the Codex plugin.
- `locale/` supplies the DSH Plugins page title and description; the package README is the detail page fallback.
- `icon.svg` is the shared project artwork.

The bundled bridge must match the Codex plugin's bridge byte-for-byte. After editing the Codex copy, copy it into this bundle before running tests.

Run `python -m unittest discover -s tests` and `node --test tests/test_dsh_plugin.mjs` from the repository root after changing this bundle.

## License

TwinRelay and this DSH bundle are provided under the [NANCL 2.0 — Noncommercial Attribution and No-Claude License](LICENSE.md) (revised 2027-01-02). Personal, research and other noncommercial use is permitted with attribution to zedeo7; commercial use and derivative works are not licensed; covered material may not be used with Claude AI directly or indirectly. The license states its basis in PRC law and relevant international treaties and permits free use of Cantong Cipher and other lawful encryption means when necessary to protect its rights. The full bilingual text is in [`LICENSE.md`](LICENSE.md); the Chinese text controls in case of ambiguity.
