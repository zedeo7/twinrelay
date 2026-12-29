<p align="center"><img src="plugins/deepseek-harness/assets/twinrelay.svg" width="96" height="96" alt="TwinRelay logo"></p>

# 双栖信使 · TwinRelay

在 Windows 上连接 Codex 和 DeepSeek Harness（DSH）。Codex 通过插件把只读任务交给 DSH；DSH 通过原生 TwinRelay 插件把任务交给 Codex。支持并行派单、双端对照、多轮联动会话和手机网页 Pocket。

Connect Codex and DeepSeek Harness (DSH) on Windows. The Codex plugin delegates read-only tasks to DSH; the native DSH bundle delegates tasks to Codex. TwinRelay also supports parallel runs, independent comparisons, linked conversations, and the TwinRelay Pocket mobile web console.

## 安装 · Install

需要 Windows x64、Python 3.9+、DSH 0.4.0-rc.2 或兼容的后续 0.4 版本，以及已安装并登录的 Codex CLI。先在两个应用里各试一次普通对话。

Requires Windows x64, Python 3.9+, DSH 0.4.0-rc.2 or a compatible later 0.4 release, and a signed-in Codex CLI. Verify that both apps can answer a normal prompt first.

1. **下载 / Download.** 从 [GitHub Releases](https://github.com/zedeo7/twinrelay/releases) 下载 Windows ZIP，解压到长期保留的目录。 Download the Windows ZIP and extract it to a permanent directory.
2. **退出 DSH 并一次安装两端 / Quit DSH and install both sides.** 先完全退出 DeepSeek Harness，再在解压目录运行 `./Install-TwinRelay.ps1`。脚本会安装 Codex 插件、写入本机 Python 和 Codex 路径，并把原生 DSH 插件装入 `desktop` profile。Quit DeepSeek Harness completely, then run the installer. It installs the Codex plugin, records the local Python and Codex paths, and adds the native DSH bundle to the `desktop` profile.
3. **启动并新开会话 / Start and open new sessions.** 重新启动 DSH，并新开一个 Codex 会话和一个 DSH 会话。DSH 工具没出现时重启一次 DSH。 Start DSH again, then open a new Codex session and a new DSH session; restart DSH once if its tools do not appear.

DSH 安装在非默认目录时，在 DSH 的 **Plugins**（插件）页面点击 **Add plugin**（添加插件），选择解压目录下的 `plugins/dsh-twinrelay`。若要让 DSH 保持运行，也可直接用这个方式安装，无需运行安装器。

If DSH is installed in a non-default directory, use **Plugins** > **Add plugin** in DSH and select `plugins/dsh-twinrelay` from the extracted directory. You can also use this route while DSH is open instead of running the installer.

若 PowerShell 阻止执行本地脚本，可在解压目录改用 `powershell -NoProfile -ExecutionPolicy Bypass -File ./Install-TwinRelay.ps1`。如果 DSH 固定在非默认目录，可追加 `-DshHome "D:\你的\DeepSeek Harness"`。

If PowerShell blocks local scripts, run `powershell -NoProfile -ExecutionPolicy Bypass -File ./Install-TwinRelay.ps1` from the extracted directory. For a custom DSH location, append `-DshHome "D:\Your\DeepSeek Harness"`.

### 手动安装 / Manual install

Codex 端：

```powershell
codex plugin marketplace add .
codex plugin add deepseek-harness@local-dsh
```

DSH 端使用上面的 **Plugins** > **Add plugin** 选择 `plugins/dsh-twinrelay`，或在普通 `dsh` CLI 的 profile 中执行 `dsh plugin --profile <profile> add <解压目录>/plugins/dsh-twinrelay`。添加后确认 **TwinRelay bridge** 已启用。桌面版 `desktop` profile 由应用管理，请优先使用 Plugins 页面或安装脚本。

For the DSH side, use **Plugins** > **Add plugin** for `plugins/dsh-twinrelay`, or run `dsh plugin --profile <profile> add <extracted>/plugins/dsh-twinrelay` for a non-Desktop CLI profile. Confirm that **TwinRelay bridge** is enabled. The Desktop app manages the `desktop` profile itself, so prefer its Plugins page or the installer.

### 旧版手动反向配置 / Legacy manual reverse setup

`./Install-TwinRelay.ps1 -PrintReverseConfig` 仍会输出旧版 DSH MCP 配置，包括服务器名 `codex_messenger`、命令、参数和环境变量。安装原生插件后不要再保留这份手动 MCP 配置，否则 DSH 会话会同时看到两套工具。

`./Install-TwinRelay.ps1 -PrintReverseConfig` still prints the old DSH MCP server settings: server name `codex_messenger`, command, arguments, and environment. After installing the native plugin, remove that manual MCP server so DSH does not show two copies of the same tools.

## 工具 · Tools

Codex 端使用不带前缀的 MCP 工具名。DSH 原生插件把同样能力注册为 `twinrelay_*`。旧版 `codex_messenger` MCP 服务器则显示为 `mcp__codex_messenger__*`。

The Codex side exposes unprefixed MCP tool names. The native DSH bundle registers the same capabilities as `twinrelay_*`. The legacy `codex_messenger` MCP server exposes them as `mcp__codex_messenger__*`.

| 能力 / Capability | Codex MCP | DSH 原生 / Native DSH |
| --- | --- | --- |
| 把一项只读任务交给另一端 / Send one read-only task | `run_task` | `twinrelay_run_task` |
| 并行派发最多三项独立任务 / Run up to three independent tasks concurrently | `run_batch` | `twinrelay_run_batch` |
| 让 Codex 与另一路 DSH 各自作答 / Compare independent Codex and DSH answers | `compare_answers` | `twinrelay_compare_answers` |
| 新建或续接联动会话 / Start or continue a linked conversation | `relay_message` | `twinrelay_relay_message` |
| 查看联动工作区和会话编号 / Inspect a link's workspace and session IDs | `conversation_info` | `twinrelay_conversation_info` |
| 联系模型前预览目标和限制 / Preview destination and limits without a model call | `preview_task` | `twinrelay_preview_task` |
| 检查本地程序发现情况 / Check local executable discovery | `connection_status` | `twinrelay_connection_status` |

在 Codex 中说「用双栖信使，把 README 和安装脚本分开交给 DSH 审阅」。在 DSH 中直接说「让 Codex 审阅 README 和安装脚本，分别给出意见」；也可以明确要求「让 Codex 和另一路 DSH 各做一遍，列出分歧」。

In Codex, ask TwinRelay to send separate README and installer reviews to DSH. In DSH, ask Codex to review the README and installer separately; the native tools are available without mentioning an MCP server. For a second opinion, explicitly ask for independent answers from Codex and a separate DSH run.

## DSH 插件 · DSH bundle

原生插件位于 `plugins/dsh-twinrelay`，是自包含的 DSH bundle。它通过 `index.js` 注册七项工具，复用随包提供的本地桥接脚本；不需要再手工添加 MCP 服务器。`engines.dsh` 声明兼容 DSH `^0.4.0-rc.2`。

The native bundle lives in `plugins/dsh-twinrelay` and is self-contained. `index.js` registers all seven tools over the bundled local bridge, so no manual MCP server is required. `engines.dsh` declares compatibility with DSH `^0.4.0-rc.2`.

安装器把本机路径写入 `plugins/dsh-twinrelay/twinrelay.local.json`。也可在 DSH 插件配置中覆盖 `python`、`codex` 和 `toolTimeoutMs`，或设置 `TWINRELAY_PYTHON`、`DSH_BRIDGE_CODEX`。工具超时默认 115 秒，每项任务最多 100 秒。修改本地 JSON 后，在 **Plugins** 中禁用再启用 **TwinRelay bridge**（或重启 DSH）以重新加载路径。

The installer records local executable paths in `plugins/dsh-twinrelay/twinrelay.local.json`. You can also override `python`, `codex`, and `toolTimeoutMs` in the plugin row config, or set `TWINRELAY_PYTHON` and `DSH_BRIDGE_CODEX`. The bridge deadline defaults to 115 seconds; each task has a 100-second limit. After editing the local JSON, disable and re-enable **TwinRelay bridge** in **Plugins** (or restart DSH) to reload the paths.

## 联动会话 · Linked conversations

需要多轮协作时，用 `relay_message` 发起联动会话；DSH 原生工具中对应 `twinrelay_relay_message`。省略 `conversation_id` 会新建联动 ID；同时省略工作目录会自动建一个空目录。也可以在首轮给出已有目录的绝对路径。接收端第一次收到消息时创建自己的原生会话，之后用同一个联动 ID 就会续接。

Use `relay_message` for multi-turn collaboration, or `twinrelay_relay_message` from the native DSH bundle. Omit `conversation_id` to create a link. An empty workspace is created automatically unless you provide an existing absolute path on the first turn. The receiving agent creates its native session on demand; later turns reuse that session.

例如，在 Codex 里说「新建联动会话，让 DSH 起草测试方案，把联动 ID 给我」。再到 DSH 里说「用这个联动 ID 请 Codex 审阅刚才的方案」。把同一个 ID 带回 Codex，可以继续请 DSH 修订。未指定 `target` 时，默认把任务交给另一端。

For example, ask Codex to start a linked conversation and have DSH draft a test plan. In DSH, use the same link ID to get a Codex review. Back in Codex, reuse the ID to ask DSH for revisions. The default target is the other agent.

- `conversation_info`（DSH 原生端为 `twinrelay_conversation_info`）在本机查看联动目录、两个原生会话 ID 和轮次，无需调用模型。 It shows the workspace, native session IDs and turn count without a model request.
- 两端使用同一个目录。每轮只交接上次接收之后最多三条对端的任务和答复片段，已有的本端上下文由原生会话保留。 Both agents use the same directory. Each turn sends up to three bounded request-and-answer excerpts from the other agent since the target last participated; the target retains its own history natively.
- 联动记录默认在 `%LOCALAPPDATA%\TwinRelay\conversations`，可用 `TWINRELAY_DATA_HOME` 自定义根目录。两边须指向同一位置。原生会话由各自的 CLI 持久化。桌面侧栏是否显示取决于客户端；当前不镜像桌面聊天。 Relay records default to `%LOCALAPPDATA%\TwinRelay\conversations`. Set the same `TWINRELAY_DATA_HOME` on both sides to override the root. Each CLI persists its native session. Sidebar visibility depends on the client; existing desktop chats are not mirrored.
- 任务以只读权限运行。交接片段可能发给另一侧的模型服务，只为可跨服务共享的内容使用联动会话。 Tasks run read-only. Handoff excerpts may be sent to the other provider, so use a link only for material you intend to share across providers.

## 手机网页 · TwinRelay Pocket

在 TwinRelay 项目根目录运行以下命令，把路径改成要联动的工作目录。手机和电脑连同一个 Wi-Fi，在手机浏览器打开终端显示的地址并输入临时口令。

```powershell
python plugins/deepseek-harness/server/pocket.py --workspace "C:/path/to/project" --lan
```

在网页选择 Codex 或 DSH，发送任务并查看结果。勾选“接着上次对话”可在两个代理之间切换并保留同一个联动 ID。也可以粘贴 TwinRelay 已有的联动 ID，继续同一个工作目录下的会话。任务使用 TwinRelay 原有的只读权限。

临时公网访问使用 Quick Tunnel，模式参考 [dsh-pocket](https://github.com/shaobeichen/dsh-pocket)。在 Windows 上可用 `winget install --id Cloudflare.cloudflared -e` 安装连接器。重开 PowerShell 后运行：

```powershell
.\Start-TwinRelayPocket.ps1 -Workspace "C:/path/to/project" -Mode QuickTunnel
```

终端会输出临时 HTTPS 地址和独立访问口令。把地址在手机浏览器打开，输入口令即可。按 Ctrl+C 同时关闭网页服务和临时隧道。每次重启会生成新的公网地址和口令。连接器未加入 PATH 时可传 `-Cloudflared C:/path/to/cloudflared.exe`。

如需固定域名和邮箱登录，把 `--lan` 改为 `--public-url https://codex.example.com`，并将域名换成自己的。公网模式只监听 `127.0.0.1:8765`。在 Cloudflare Zero Trust 中为该域名配置 Access 应用和邮箱允许列表，再配置命名 Tunnel 指向 `http://127.0.0.1:8765`，启用 **Protect with Access** 并选择该应用。保持电脑、网页进程和 `cloudflared` 运行。手机先通过 Access 登录，再输入终端口令。[Cloudflare 配置步骤](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/self-hosted-public-app/)

## 数据与权限 · Data and permissions

预览、联动会话查询与诊断在本机运行。派单或发送联动消息时，任务及目标代理使用的上下文可能发往对应模型服务，并产生账户用量。双端对照会向 Codex 和另一路 DSH 各发一份任务。批量和对照结果会保留单项错误，任务超时为 100 秒。

Preview, conversation lookup, and diagnostics run locally. Delegation or a linked-conversation turn can send your prompt and context used by the target agent to its model provider and incur usage. Comparison sends the same task to Codex and a separate DSH run. Independent failures are preserved. Each task has a 100-second timeout.

两边都以只读模式启动目标代理，空工作区使用临时目录。指定的工作区是起始目录，不能当作文件读取边界。已转交的任务不能通过桥接再次派单；原生 DSH 工具沿用同一递归保护。

Both sides launch target agents in read-only mode. Without a workspace, they start in a temporary directory. An explicit workspace is a starting directory, not a file-read boundary. Delegated tasks are blocked from relaying through the bridge again; the native DSH tools use the same guard.

DSH 原生工具把短暂的中间文件放在当前会话工作区，正常结束后自动删除。若进程被强制终止，工作区里可能残留 `dsh-codex-*` 或 `codex-dsh-*` 目录，可以安全删除。

The native DSH tools place short-lived intermediate files in the current session workspace and remove them after each task. If a process is terminated forcefully, a `dsh-codex-*` or `codex-dsh-*` directory may remain in the workspace and can be deleted safely.

## 排查与卸载 · Troubleshoot and uninstall

- **DSH 看不到插件或工具 / DSH cannot see the bundle or tools.** 确认 DSH 版本满足 `^0.4.0-rc.2`，在 **Plugins** 中确认 **TwinRelay bridge** 已启用，然后新开会话；必要时重启 DSH。 Check the DSH version, confirm **TwinRelay bridge** is enabled, open a new session, and restart DSH if needed.
- **找不到程序 / Executable not found.** 重新运行安装器，或修改 `plugins/dsh-twinrelay/twinrelay.local.json` 中的 `python`、`codex` 路径，然后禁用再启用 **TwinRelay bridge**（或重启 DSH）。旧版手动 MCP 配置仍使用 `TWINRELAY_DSH_HOME`、`DSH_BRIDGE_CODEX`。 Rerun the installer or edit the paths in `twinrelay.local.json`, then disable and re-enable **TwinRelay bridge** (or restart DSH). The legacy manual MCP setup still uses `TWINRELAY_DSH_HOME` and `DSH_BRIDGE_CODEX`.
- **同时看到两套工具 / Two copies of the tools.** 删除旧的手动 `codex_messenger` MCP 服务器，保留原生 **TwinRelay bridge** 即可。 Remove the manual `codex_messenger` MCP server and keep the native bundle.
- **诊断正常但派单失败 / Diagnostics pass, but delegation fails.** 检查目标应用登录、网络与账户用量。 Check the target app’s login, connectivity, and usage limits.
- **卸载 / Uninstall.** 在 DSH 的 **Plugins** 中禁用或移除 **TwinRelay bridge**，删除仍存在的旧 `codex_messenger` 配置，再运行 `codex plugin remove deepseek-harness@local-dsh`。 Disable or remove **TwinRelay bridge** in DSH, delete any remaining legacy `codex_messenger` configuration, then run `codex plugin remove deepseek-harness@local-dsh`.

## 开发与报告问题 · Development and reporting bugs

```powershell
python -m unittest discover -s tests
node --test tests/test_dsh_plugin.mjs
```

测试覆盖桥接协议、递归保护、批量与对照错误、联动会话、DSH bundle 清单，以及原生工具注册和预览。The tests cover the bridge protocol, recursion guard, batch and comparison failures, linked conversations, DSH bundle metadata, and native tool registration and preview.

提交 GitHub Issue 时，请附 Windows、Python、Codex、DSH 版本和可公开的错误信息。请勿附任务正文、凭据或私有目录内容。

When filing a GitHub Issue, include Windows, Python, Codex, and DSH versions plus a sanitized error message. Omit task content, credentials, and private directory contents.
