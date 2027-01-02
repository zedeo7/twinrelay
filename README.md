<p align="center"><img src="plugins/deepseek-harness/assets/twinrelay.svg" width="96" height="96" alt="TwinRelay logo"></p>

# 双栖信使 · TwinRelay

> **TwinRelay 1.7.0. 局域网与原生 DSH Web 可用；公网 HTTPS 尚未验证通过 / Public HTTPS validation is pending.**
> 桌面侧栏和本机手机尺寸浏览器已经通过验证。用真实手机测试请看 [手机手把手教程](./PHONE-TEST.md)。
> Native sidebars and local mobile-width testing passed. Follow the [phone test guide](./PHONE-TEST.md) to verify public access on a real phone.

在 Windows 上连接 Codex 和 DeepSeek Harness（DSH）。Codex 通过插件把只读任务交给 DSH；DSH 通过原生 TwinRelay 插件把任务交给 Codex。支持并行派单、双端对照、多轮联动会话、原生侧栏同步和手机网页 Pocket。

Connect Codex and DeepSeek Harness (DSH) on Windows. The Codex plugin delegates read-only tasks to DSH; the native DSH bundle delegates tasks to Codex. TwinRelay also supports parallel runs, independent comparisons, linked conversations, native sidebar sync, and the TwinRelay Pocket mobile web console.

## 安装 · Install

需要 Windows x64、Python 3.9+、DSH 0.4.0-rc.2 或兼容的后续 0.4 版本，以及已安装并登录的 Codex CLI。先在两个应用里各试一次普通对话。

Requires Windows x64, Python 3.9+, DSH 0.4.0-rc.2 or a compatible later 0.4 release, and a signed-in Codex CLI. Verify that both apps can answer a normal prompt first.

1. **下载 / Download.** 从 GitHub 下载 ZIP（或 [Releases](https://github.com/zedeo7/twinrelay/releases)），解压到长期保留的目录。 Download the ZIP from GitHub (or Releases) and extract it to a permanent directory.
2. **退出 DSH 并一次安装两端 / Quit DSH and install both sides.** 先完全退出 DeepSeek Harness，再在解压目录运行 `./Install-TwinRelay.ps1`。脚本会安装 Codex 插件、写入本机 Python 路径（Codex 自动发现）、装入原生 DSH bundle，并接入 DSH 原生侧栏连接器；不会再写入旧版反向 MCP。 Quit DeepSeek Harness completely, then run the installer. It installs the Codex plugin, records the local Python path, auto-discovers Codex, adds the native DSH bundle, and enables the native sidebar connector without adding the legacy reverse MCP row.
3. **启动并新开会话 / Start and open new sessions.** 重新启动 DSH，并新开一个 Codex 会话和一个 DSH 会话。DSH 工具没出现时重启一次 DSH。 Start DSH again, then open a new Codex session and a new DSH session; restart DSH once if its tools do not appear.

两端也可以分别安装或升级：`./Install-TwinRelayCodex.ps1`（仅 Codex 插件）或 `./Install-TwinRelayDsh.ps1`（仅 DSH bundle 与侧栏连接器）；等价于主安装器的 `-Component Both|Codex|Dsh`。

Install or upgrade either side independently with `./Install-TwinRelayCodex.ps1` (Codex plugin only) or `./Install-TwinRelayDsh.ps1` (DSH bundle and sidebar connector only); these wrap `Install-TwinRelay.ps1 -Component Both|Codex|Dsh`.

DSH 安装在非默认目录时，在 DSH 的 **Plugins**（插件）页面点击 **Add plugin**（添加插件），选择解压目录下的 `plugins/dsh-twinrelay`，再运行 `./Install-TwinRelayDshDesktop.ps1 -SkipReverseMcp` 接入原生侧栏。若要让 DSH 保持运行，也可以这样安装，无需运行主安装器。

If DSH is installed in a non-default directory, use **Plugins** > **Add plugin** for `plugins/dsh-twinrelay`, then run `./Install-TwinRelayDshDesktop.ps1 -SkipReverseMcp` to enable native sidebar sync. You can also use this route while DSH is open instead of running the main installer.

若 PowerShell 阻止执行本地脚本，可在解压目录改用 `powershell -NoProfile -ExecutionPolicy Bypass -File ./Install-TwinRelay.ps1`。如果 DSH 固定在非默认目录，可追加 `-DshHome "D:\你的\DeepSeek Harness"`。

If PowerShell blocks local scripts, run `powershell -NoProfile -ExecutionPolicy Bypass -File ./Install-TwinRelay.ps1` from the extracted directory. For a custom DSH location, append `-DshHome "D:\Your\DeepSeek Harness"`.

### 手动安装 / Manual install

Codex 端：

```powershell
codex plugin marketplace add .
codex plugin add deepseek-harness@local-dsh
```

DSH 端使用上面的 **Plugins** > **Add plugin** 选择 `plugins/dsh-twinrelay`，或在普通 `dsh` CLI 的 profile 中执行 `dsh plugin --profile <profile> add <解压目录>/plugins/dsh-twinrelay`。添加后确认 **TwinRelay bridge** 已启用。桌面版 `desktop` profile 由应用管理；原生侧栏再运行 `./Install-TwinRelayDshDesktop.ps1 -SkipReverseMcp`。

For the DSH side, use **Plugins** > **Add plugin** for `plugins/dsh-twinrelay`, or run `dsh plugin --profile <profile> add <extracted>/plugins/dsh-twinrelay` for a non-Desktop CLI profile. Confirm that **TwinRelay bridge** is enabled. The Desktop app manages the `desktop` profile itself; run `./Install-TwinRelayDshDesktop.ps1 -SkipReverseMcp` for its native sidebar connector.

### 旧版手动反向配置 / Legacy manual reverse setup

`./Install-TwinRelay.ps1 -PrintReverseConfig` 仍会输出旧版 DSH MCP 配置：服务器名 `codex_messenger`、命令、参数和超时；Codex 路径由桥接动态发现，不再写死版本目录。单独运行 `./Install-TwinRelayDshDesktop.ps1`（不带 `-SkipReverseMcp`）也会在缺少该服务器时写入旧版反向 MCP。安装原生插件后应禁用或删除旧版 `codex_messenger`，否则 DSH 会话会同时看到两套工具。

`./Install-TwinRelay.ps1 -PrintReverseConfig` still prints the old DSH MCP server settings: server name `codex_messenger`, command, arguments, and timeout. Codex is discovered dynamically, so no versioned executable path is pinned. Running `./Install-TwinRelayDshDesktop.ps1` without `-SkipReverseMcp` also adds that legacy reverse MCP row when it is missing. After installing the native plugin, disable or remove the legacy `codex_messenger` server so DSH does not show two copies of the same tools.

## 工具 · Tools

Codex 端使用不带前缀的 MCP 工具名。DSH 原生插件把同样能力注册为 `twinrelay_*`。旧版 `codex_messenger` MCP 服务器则显示为 `mcp__codex_messenger__*`。

The Codex side exposes unprefixed MCP tool names. The native DSH bundle registers the same capabilities as `twinrelay_*`. The legacy `codex_messenger` MCP server exposes them as `mcp__codex_messenger__*`.

| 能力 / Capability | Codex MCP | DSH 原生 / Native DSH |
| --- | --- | --- |
| 把一项只读任务交给另一端 / Send one read-only task | `run_task` | `twinrelay_run_task` |
| 并行派发最多三项独立任务 / Run up to three independent tasks concurrently | `run_batch` | `twinrelay_run_batch` |
| 让 Codex 与另一路 DSH 各自作答 / Compare independent Codex and DSH answers | `compare_answers` | `twinrelay_compare_answers` |
| 新建或续接联动会话 / Start or continue a linked conversation | `relay_message` | `twinrelay_relay_message` |
| 查看联动工作区和会话编号，或列出并筛选联动会话 / Inspect a link, or list and filter linked conversations | `conversation_info` | `twinrelay_conversation_info` |
| 联系模型前预览目标和限制 / Preview destination and limits without a model call | `preview_task` | `twinrelay_preview_task` |
| 检查本地程序发现情况 / Check local executable discovery | `connection_status` | `twinrelay_connection_status` |
| 运行本地健康检查 / Run local health diagnostics | `doctor` | `twinrelay_doctor` |
| 修改联动标签或软归档 / Relabel or soft-archive a link | `update_conversation` | `twinrelay_update_conversation` |
| 将已有 Codex 原生会话纳入联动 / Adopt an existing Codex native session | `link_conversation` | `twinrelay_link_conversation` |
| 注册或注销数据根 / Register or unregister a data root | `register_data_root` | `twinrelay_register_data_root` |

在 Codex 中说「用双栖信使，把 README 和安装脚本分开交给 DSH 审阅」。在 DSH 中直接说「让 Codex 审阅 README 和安装脚本，分别给出意见」；也可以明确要求「让 Codex 和另一路 DSH 各做一遍，列出分歧」。

In Codex, ask TwinRelay to send separate README and installer reviews to DSH. In DSH, ask Codex to review the README and installer separately; the native tools are available without mentioning an MCP server. For a second opinion, explicitly ask for independent answers from Codex and a separate DSH run.

## DSH 插件 · DSH bundle

原生插件位于 `plugins/dsh-twinrelay`，是自包含的 DSH bundle。它通过 `index.js` 注册十一项工具，复用随包提供的本地桥接脚本；不需要再手工添加 MCP 服务器。`engines.dsh` 声明兼容 DSH `^0.4.0-rc.2`。

The native bundle lives in `plugins/dsh-twinrelay` and is self-contained. `index.js` registers all eleven tools over the bundled local bridge, so no manual MCP server is required. `engines.dsh` declares compatibility with DSH `^0.4.0-rc.2`.

安装器只把本机 Python 路径和超时写入 `plugins/dsh-twinrelay/twinrelay.local.json`，不固定 Codex 版本路径。桥接每次调用按以下顺序解析 `codex.exe`：仍存在的 `codex` 配置或 `DSH_BRIDGE_CODEX`、`PATH`、Codex Desktop 的 `bin` 目录下最新的可用版本。失效的旧配置会被跳过，并在连接状态中标记出来。也可在 DSH 插件配置中覆盖 `python`、`codex` 和 `toolTimeoutMs`。工具超时默认 115 秒，每项任务最多 100 秒。修改本地 JSON 后，在 **Plugins** 中禁用再启用 **TwinRelay bridge**（或重启 DSH）以重新加载。

The installer records only the local Python path and timeout in `plugins/dsh-twinrelay/twinrelay.local.json`; it does not pin a versioned Codex executable. On every call the bridge resolves `codex.exe` in this order: a still-existing configured `codex` path or `DSH_BRIDGE_CODEX`, `PATH`, then the newest existing `codex.exe` under Codex Desktop's `bin` directory. A stale pin is skipped and reported by connection status. You can also override `python`, `codex`, and `toolTimeoutMs` in the plugin row config. The bridge deadline defaults to 115 seconds; each task has a 100-second limit. After editing the local JSON, disable and re-enable **TwinRelay bridge** in **Plugins** (or restart DSH) to reload.

DSH 的配置/健康界面仍优先保持低风险：本轮通过 `twinrelay_doctor` 提供完整本地检查，不引入需要宿主私有依赖的客户端页面；配置继续使用插件行或 `twinrelay.local.json`，修改后重载插件即可。

DSH configuration and health stay low-risk in this release: `twinrelay_doctor` supplies the full local check without a client page that would depend on host-private packages. Configuration still uses the plugin row or `twinrelay.local.json`; reload the plugin after editing it.

## 健康检查、日志与数据根 · Health, logs and data roots

- `doctor` / `twinrelay_doctor` 不调用模型，只检查 Python、Codex 发现链与失效配置、DSH 宿主、已注册数据根、损坏记录、缺失工作区、重复原生会话 ID、DSH 桌面连接器和最近失败。返回每项 `pass|warn|fail|info` 与修复建议。
- Codex 派单失败在 `structuredContent.error` 中返回 `code`、`retryable`、可用的 `retryHint` 和脱敏 `detail`。常见代码包括 `codex_missing`、`codex_usage_limit`、`codex_auth`、`thread_busy`、`sandbox_denied`、`network_error` 和 `timeout`。不会为了分类而自动重试模型请求。
- 诊断日志位于 `%LOCALAPPDATA%\TwinRelay\logs\bridge.jsonl`（可用 `TWINRELAY_STATE_HOME` 改根目录），自动轮转。默认只记工具名、耗时、结果、可选会话 ID 和错误码，不记录任务、回答、标签或工作区；设置 `TWINRELAY_DISABLE_LOG=1` 可关闭。
- 数据根登记文件位于 `%LOCALAPPDATA%\TwinRelay\data-roots.json`。用 `register_data_root` 显式登记数据主目录或 `conversations` 目录；`conversation_info(scope="all")` 只读取当前根和已登记根，不扫描任意目录。注销只移除登记，不删除文件。
- 自定义 `TWINRELAY_DATA_HOME` 在新建联动或纳入已有会话时自动登记；只读列表不会偷偷写登记文件。

`doctor` / `twinrelay_doctor` checks Python, Codex discovery and stale pins, the DSH host, registered data roots, malformed records, missing workspaces, duplicate native session IDs, the desktop connector, and recent failures without calling a model. Each check returns `pass|warn|fail|info`.

Codex failures expose structured `error.code`, `retryable`, an optional `retryHint`, and a redacted `detail` in `structuredContent.error`. Common codes include `codex_missing`, `codex_usage_limit`, `codex_auth`, `thread_busy`, `sandbox_denied`, `network_error`, and `timeout`. TwinRelay never retries a model request merely to classify it.

Redacted diagnostics are appended to `%LOCALAPPDATA%\TwinRelay\logs\bridge.jsonl` (root configurable with `TWINRELAY_STATE_HOME`) and rotate automatically. Records contain the tool, duration, outcome, optional conversation ID, and error code, never prompts, answers, labels, or workspaces. Set `TWINRELAY_DISABLE_LOG=1` to disable logging.

Explicit roots are stored in `%LOCALAPPDATA%\TwinRelay\data-roots.json`. `register_data_root` accepts a TwinRelay data home or its `conversations` directory; `conversation_info(scope="all")` reads only the current root and registered roots. Unregistering never deletes files. A custom `TWINRELAY_DATA_HOME` is auto-registered only when a link is created or adopted, not by read-only listings.

## 会话管理与已有会话纳入 · Conversation management and adoption

- `update_conversation` 接受 `conversation_id`、可选 `label` 与 `archived`；设置 `archived=true` 后默认列表隐藏它，但文件和原生历史保留，仍可用联动 ID 继续会话。`label=""` 可清空标签。
- `link_conversation` 支持 `target="codex"`、`session_id`、已存在绝对 `workspace` 和可选 `label`。它读取本机 Codex 会话 JSONL 的首条 `session_meta`（`CODEX_HOME` 或 `~/.codex/sessions`）校验会话 ID 与工作区，再检查是否已纳入其他联动；新记录默认不导入历史轮次。`target="deepseek-harness"` 当前会明确返回 `unsupported_target`，DSH 原生会话通过首轮 `relay_message` 创建。
- 多根查询与单根操作都使用明确 `scope`：`current` 是默认值，`all` 只包含当前根与登记根；同一 ID 在多个根重复时会返回 `conversation_ambiguous`，不会随意挑选。

`update_conversation` accepts `conversation_id` plus optional `label` and `archived`. Archiving hides a link from default listings while keeping every file and native history; archived links remain continuable. An empty label clears it.

`link_conversation` accepts `target="codex"`, a native `session_id`, an existing absolute `workspace`, and an optional `label`. It validates the ID and workspace using the first `session_meta` record in local Codex session JSONL under `CODEX_HOME` or `~/.codex/sessions`, rejects duplicates, and creates a link with no history copied. `target="deepseek-harness"` currently returns `unsupported_target`; DSH sessions continue to be created by the first `relay_message` turn.

Both multi-root queries and single-root actions use an explicit scope. `current` is the default; `all` covers only the current and registered roots. A duplicate ID across roots returns `conversation_ambiguous` instead of selecting arbitrarily.

## 联动会话 · Linked conversations

需要多轮协作时，用 `relay_message` 发起联动会话；DSH 原生工具中对应 `twinrelay_relay_message`。省略 `conversation_id` 会新建联动 ID；同时省略工作目录会自动建一个空目录。也可以在首轮给出已有目录的绝对路径。接收端第一次收到消息时创建自己的原生会话，之后用同一个联动 ID 就会续接。

Use `relay_message` for multi-turn collaboration, or `twinrelay_relay_message` from the native DSH bundle. Omit `conversation_id` to create a link. An empty workspace is created automatically unless you provide an existing absolute path on the first turn. The receiving agent creates its native session on demand; later turns reuse that session.

例如，在 Codex 里说「新建联动会话，让 DSH 起草测试方案，把联动 ID 给我」。再到 DSH 里说「用这个联动 ID 请 Codex 审阅刚才的方案」。把同一个 ID 带回 Codex，可以继续请 DSH 修订。未指定 `target` 时，默认把任务交给另一端。

For example, ask Codex to start a linked conversation and have DSH draft a test plan. In DSH, use the same link ID to get a Codex review. Back in Codex, reuse the ID to ask DSH for revisions. The default target is the other agent.

- `conversation_info`（DSH 原生端为 `twinrelay_conversation_info`）在本机查看联动元数据，无需调用模型。它接受联动 UUID、也可接受联动记录里的原生会话 ID；省略 `conversation_id` 会用 `scope` 参数列出当前根（默认）或所有已登记根的联动会话，并支持 `workspace` 片段筛选与 `include_archived`。普通主会话未登记时返回带说明的 `conversation_not_found`，不会冒充联动会话。 `conversation_info` (or `twinrelay_conversation_info`) reads link metadata locally without a model call. It accepts a TwinRelay UUID or a native session ID stored in a link; omitting `conversation_id` lists links under `scope` (`current` by default or `all` registered roots), with optional `workspace` substring filtering and `include_archived`. A standalone native session returns an explanatory `conversation_not_found` instead of being treated as a link.
- 两端使用同一个目录。每轮只交接上次接收之后最多三条对端的任务和答复片段，已有的本端上下文由原生会话保留。 Both agents use the same directory. Each turn sends up to three bounded request-and-answer excerpts from the other agent since the target last participated; the target retains its own history natively.
- 联动记录默认在 `%LOCALAPPDATA%\TwinRelay\conversations`，可用 `TWINRELAY_DATA_HOME` 自定义根目录。两边须指向同一位置。原生会话由各自的 CLI 持久化。启用下面的原生侧栏连接后，Pocket 会同步已联动聊天里完成的文本问答。 Relay records default to `%LOCALAPPDATA%\TwinRelay\conversations`. Set the same `TWINRELAY_DATA_HOME` on both sides to override the root. Each CLI persists its native session. With native integration enabled, Pocket mirrors completed text turns only from linked desktop chats.
- 任务以只读权限运行。交接片段可能发给另一侧的模型服务，只为可跨服务共享的内容使用联动会话。 Tasks run read-only. Handoff excerpts may be sent to the other provider, so use a link only for material you intend to share across providers.

## 原生侧栏与同步 · Native sidebars and sync

安装器在检测到 DSH 桌面配置时会接入 TwinRelay Host 连接器，并已安装原生 DSH 工具，因此不会同时写入旧版 `codex_messenger` MCP。已装旧版的用户可以单独运行 `./Install-TwinRelayDshDesktop.ps1 -SkipReverseMcp` 更新侧栏连接；还未安装原生 DSH 插件时，不带参数的脚本会同时添加旧版反向 MCP。如果桌面端未热加载，退出并重新打开 DSH。新联动会话首次发给 DSH 时，会在 DSH 中登记工作区、建立并置顶原生会话。在支持本地 App Server 分组操作的 Codex 版本，首次发给 Codex 则会进入 **TwinRelay** 侧栏分组。

The installer adds the TwinRelay host connector when it finds a DSH Desktop profile, and because it also installs the native DSH bundle, it does not add the legacy `codex_messenger` MCP row. Existing installations can run `./Install-TwinRelayDshDesktop.ps1 -SkipReverseMcp` to update the sidebar connector; without the native bundle, running the script without that switch also adds the legacy reverse MCP. Restart DSH if it does not hot-load the connector. The first linked DSH turn registers its workspace and pins a native chat. On Codex builds that support local App Server section operations, the first linked Codex turn is added to the **TwinRelay** sidebar section.

从任一原生侧栏进入这条联动会话，发送消息并等回复完成。Pocket 的会话详情会同步两边近期已完成的文本问答，每条联动会话在本地最多保留 100 轮镜像；普通聊天、工具输出、推理和附件不会同步。手机上打开同一条会话无需输入联动 ID。早期由 DSH 命令行创建的会话保留在原来的历史中；第一次用桌面连接器派单时创建新的 DSH 原生会话，Pocket 仍保留已有交接记录。

Open the linked chat from either native sidebar and send a message. Pocket imports recent completed text prompt-and-response pairs and keeps up to 100 mirrored turns locally per linked chat. Unlinked chats, tool output, reasoning, and attachments are excluded. No ID is needed to select the chat on a phone. Legacy headless DSH history is preserved; the first Desktop handoff opens a new native chat while Pocket keeps the previous relay record.

DSH 桌面已打开时，Pocket 将任务发给同一个 DSH Host，因此桌面和手机使用同一原生会话。若 Codex 桌面 Host 持有线程写入锁，Pocket 仍能读取已提交的内容，但会拒绝另起 CLI 写入，避免造成两份并行历史。可以在已有 Codex 桌面会话继续，或等 Host 释放写入锁后再从 Pocket 发送。

With DSH Desktop running, Pocket submits to the same DSH Host and native session. If Codex Desktop is holding a thread's writer lock, Pocket can still read completed turns, but refuses to launch a second writer. Continue in the existing Codex chat, or send from Pocket after the desktop host releases the thread.

## 手机与电脑网页 · TwinRelay Pocket

Pocket 从磁盘读取联动会话。登录后从列表点选会话、查看最近消息，再选择 Codex 或 DSH 继续。可收藏打开后的会话链接；链接不含口令。关闭或重启 Pocket 不会删除会话。

Pocket reads linked chats from disk. Sign in, select a chat, and send the next message to Codex or DSH. Bookmark the selected chat if desired; its URL contains no passcode. Restarting Pocket does not delete conversations.

```powershell
.\Start-TwinRelayPocket.ps1 -Workspace "C:/path/to/project" -Mode Local
.\Start-TwinRelayPocket.ps1 -Workspace "C:/path/to/project" -Mode QuickTunnel
```

本机验证用 `Local`；跨网络用 `QuickTunnel`。第二种需要 Cloudflare 的 `cloudflared`（Windows 可用 `winget install --id Cloudflare.cloudflared -e`，或用 `-Cloudflared` 指定其路径）。把电脑终端显示的临时 HTTPS 地址在手机浏览器打开，再输入终端口令。停止终端会关闭临时入口。

Use `Local` on the host or `QuickTunnel` for access from another network. Quick Tunnel requires Cloudflare's `cloudflared`. Open the displayed temporary HTTPS URL on the phone and enter the passcode separately. Stopping the launcher closes the temporary endpoint.

默认只展示指定工作区的会话。需要访问 TwinRelay 自动创建的工作目录时加 `-IncludeManaged`，这会扩大该口令可以访问的会话范围。两端已有原生对话中，Pocket 只显示通过 TwinRelay 交接的记录。

By default, only chats tied to the selected workspace are visible. `-IncludeManaged` explicitly expands access to conversations with workspaces created by TwinRelay. Pocket only displays turns relayed via TwinRelay.

对已有 Codex 线程，Pocket 在有原生 ID 时提供“在 Codex 桌面端打开”。该链接依赖设备上的 Codex URL 协议处理器。Pocket 列表与 Codex、DSH 的原生侧栏是独立的，手机使用浏览器续聊。

Pocket offers an “Open in Codex Desktop” link when the thread has a native Codex ID and the device has a Codex URL handler. Phones continue chats in the browser; the same linked chats can have native desktop entries.

在支持侧栏工具的 Codex 桌面端，可说「把这条 TwinRelay 联动会话置顶到侧栏」。已有的 Codex 原生线程可置顶，Pocket 会同步这条联动会话已完成的文本消息。

On Codex desktop hosts with sidebar tools, ask to pin the existing TwinRelay Codex thread. Pocket incorporates completed text turns from the linked native thread.

### 在 Pocket 打开真正的 DSH Web · Open native DSH Web from Pocket

Pocket 的「打开原生 DSH」入口会打开 DeepSeek Harness 自己的 Web 前端。它在独立标签页运行，使用 DSH 自己的登录。两套页面都保留：Pocket 用于双引擎联动，原生 DSH Web 用于 DSH 的工作区、会话和设置。

The **Open native DSH** button opens the official DeepSeek Harness Web frontend in a separate tab with its own DSH login. Pocket remains available for linked conversations.

**同一 Wi-Fi / Trusted LAN**：把下面的 IP 换成运行 Pocket 的电脑的局域网 IPv4 地址。电脑与手机必须在同一个可信网络。

```powershell
$test = Join-Path $env:USERPROFILE 'Documents\TwinRelay-Phone-Test'
New-Item -ItemType Directory -Force -Path $test | Out-Null
python .\plugins\deepseek-harness\server\pocket.py --workspace $test --lan --dsh-web --dsh-web-host 192.168.0.105
```

如果 PowerShell 允许运行脚本，也可用 `.\Start-TwinRelayPocket.ps1 -Workspace $test -Mode LAN -DshWeb -DshWebHost 192.168.0.105`。只在这台电脑测试时，运行时把 `--lan --dsh-web-host 192.168.0.105` 去掉，保留 `--dsh-web`。

On the same PC, keep `--dsh-web` and omit the LAN flags. On Wi-Fi, use your PC's private IPv4. The PowerShell launcher also accepts `-Mode LAN -DshWeb -DshWebHost <IP>`.

1. 手机先打开电脑终端显示的 Pocket 地址，输入 **Pocket 访问口令**。 Open Pocket and enter its passcode.
2. 点 **打开原生 DSH**。首次打开按 DSH 的提示登录，可粘贴电脑终端里单独显示的 **DSH Web login URL**。 Open native DSH and sign in with the separate private DSH login URL shown on the PC.
3. 在两个标签页之间切换就能回到联动会话。测完按 **Ctrl+C**，Pocket 会同时关闭它启动的 DSH Web。 Switch browser tabs to return to Pocket. Ctrl+C stops both servers started by the launcher.

如果 DSH Web 已有自己的入口，可用 `--dsh-web-url` 绑定不含登录口令的根地址。公网 Pocket 只接受单独受保护的 HTTPS DSH Web 入口，**不会把原生 DSH Web 自动转发到 Pocket 隧道**。DSH 原生页面使用自己的工具权限和工作区设置。不要用公网临时地址测试真实项目。

For an existing DSH Web deployment, point `--dsh-web-url` to its clean root URL. Public Pocket accepts a separately protected HTTPS endpoint only; it does not proxy native DSH Web through the Pocket tunnel. The native DSH host has its own workspace and permissions. Use the LAN path for the first test.


### Codex 原生会话接力 · Continue in native Codex

选择一条已经有 Codex 回复的联动会话，展开 **Codex 原生会话**。电脑可以使用桌面深链接。手机若已完成官方配对，复制 Pocket 显示的当前原生标题，在 ChatGPT App 的 **Codex / Remote** 中选择已配对电脑，再按标题找会话。普通 HTTP 局域网页会尝试选中标题，供手机系统菜单复制。

Select a linked conversation with a Codex turn and expand **Native Codex**. On desktop, use the documented native thread link. On mobile, use the current native title in the official **Codex / Remote** view on the already paired computer. Ordinary LAN HTTP may require using your phone's system menu to copy the selected title.

官方配对由 ChatGPT 管理。Pocket 只从本机 App Server 读取联动对话的标题，不读取配对信息。手机端要从 ChatGPT App 选择主机；桌面会话链接没有官方保证能从手机浏览器跳到指定会话。 [官方手机说明](https://learn.chatgpt.com/docs/mobile) · [桌面深链接](https://learn.chatgpt.com/docs/reference/commands)

ChatGPT manages device pairing. Pocket reads only the linked thread title from the local Codex App Server for this handoff. The official phone flow selects the connected host in ChatGPT; the documented thread links target desktop.


## 手机工作阅读 · Mobile work reader

Pocket 将标题、列表、表格和代码块按类型显示。长代码和表格可独立横向滚动，不会撑宽整个手机页面。新记录每轮保留最多 24,000 字符，以前被截断的旧记录不会自动加长。

Pocket renders headings, lists, tables and code blocks. Wide code and tables scroll independently of the page. New records store up to 24,000 characters per answer. Previously truncated history stays truncated.

- **Codex 原生移动端 / Native Codex on mobile:** use [ChatGPT Remote](https://developers.openai.com/blog/mastering-codex-remote-for-engineering) from a paired phone and host for native approvals, terminal, file changes and richer task state.
- **TwinRelay Pocket:** use this browser view when you want one linked conversation across DSH and Codex. It displays completed text, including Markdown, and does not mirror desktop layout, terminal, attachments or approval UI.
- **DSH 原生页面 / Native DSH Web:** [dsh-pocket](https://github.com/shaobeichen/dsh-pocket) relays the DSH Web frontend itself. Codex's documented [App Server](https://developers.openai.com/blog/codex-as-a-platform) supplies thread and turn data for custom clients; Pocket uses its own browser interface.

## Pocket 三页与联动项目 · Three tabs and project selection

- **联动**保留传统聊天界面。选择联动项目后，新会话的 DSH 和 Codex 任务从同一个目录开始。切换项目会换一组会话；已有会话仍归原项目。
  **Relay** keeps the chat interface. Both agents start new linked chats in the selected directory. Switching projects changes the conversation list; existing chats keep their original workspace.
- **DSH 原生**打开 DSH 自己的 Web 界面。Pocket 在同一主机启动的 DSH Web 可内嵌；也可以单独打开完成 DSH 登录。外部配置的 DSH Web 入口以独立页面打开。
  **Native DSH** embeds the official Web frontend launched on the same host, with an option to open it separately for DSH authentication. External native Web endpoints open separately.
- **Codex 原生**显示当前会话的官方桌面打开链接、原生标题和手机接力入口。手机在已配对的 ChatGPT App 中继续，Pocket 不读取配对资料。
  **Native Codex** shows the current desktop link and actual native title. Mobile continuation uses the already paired ChatGPT App.

启动时用 `--workspace` 指定默认项目，用可重复的 `--project` 加入其他项目。手机端只能选这些已授权目录；添加项目后重启 Pocket。若使用 `--include-managed`，TwinRelay 自动生成的工作区仍只在默认项目下显示。

Use `--workspace` for the default project and repeat `--project` to allow additional directories. Restart Pocket to change the allowlist. With `--include-managed`, managed workspaces appear only under the default project.

```powershell
python .\plugins\deepseek-harness\server\pocket.py --workspace "C:\Projects\A" --project "C:\Projects\B" --lan --dsh-web --dsh-web-host 192.168.0.105
```

PowerShell 启动器对应参数为 `-Workspace "C:\Projects\A" -Project @("C:\Projects\B")`。把示例 IP 换成启动 Pocket 的电脑的局域网地址。

## 数据与权限 · Data and permissions

预览、联动会话查询与诊断在本机运行。派单或发送联动消息时，任务及目标代理使用的上下文可能发往对应模型服务，并产生账户用量。双端对照会向 Codex 和另一路 DSH 各发一份任务。批量和对照结果会保留单项错误，任务超时为 100 秒。

Preview, conversation lookup, and diagnostics run locally. Delegation or a linked-conversation turn can send your prompt and context used by the target agent to its model provider and incur usage. Comparison sends the same task to Codex and a separate DSH run. Independent failures are preserved. Each task has a 100-second timeout.

两边都以只读模式启动目标代理，空工作区使用临时目录。指定的工作区是起始目录，不能当作文件读取边界。已转交的任务不能通过桥接再次派单；原生 DSH 工具沿用同一递归保护。

Both sides launch target agents in read-only mode. Without a workspace, they start in a temporary directory. An explicit workspace is a starting directory, not a file-read boundary. Delegated tasks are blocked from relaying through the bridge again; the native DSH tools use the same guard.

DSH 原生工具把短暂的中间文件放在当前会话工作区，正常结束后自动删除。若进程被强制终止，工作区里可能残留 `dsh-codex-*` 或 `codex-dsh-*` 目录，可以安全删除。

The native DSH tools place short-lived intermediate files in the current session workspace and remove them after each task. If a process is terminated forcefully, a `dsh-codex-*` or `codex-dsh-*` directory may remain in the workspace and can be deleted safely.

## 排查与卸载 · Troubleshoot and uninstall

- **DSH 看不到插件或工具 / DSH cannot see the bundle or tools.** 确认 DSH 版本满足 `^0.4.0-rc.2`，在 **Plugins** 中确认 **TwinRelay bridge** 已启用，然后新开会话；必要时重启 DSH。 Check the DSH version, confirm **TwinRelay bridge** is enabled, open a new session, and restart DSH if needed.
- **找不到程序 / Executable not found.** 先看 `connection_status` 的 `executable`、`executableSource` 与 `staleConfiguredExecutable`：失效的旧路径会自动回退到 `PATH` 或 Codex Desktop 最新版本目录，无需手工追着版本目录改配置。若仍为空，确认 Codex Desktop 已安装并更新，或设置有效的 `python` / `codex` 路径后重启桥接。旧版手动 MCP 配置仍使用 `TWINRELAY_DSH_HOME`、`DSH_BRIDGE_CODEX`。 Check `executable`, `executableSource`, and `staleConfiguredExecutable` in connection status first: a stale pin falls back to `PATH` or the newest Codex Desktop version directory automatically. If it is still empty, verify Codex Desktop is installed or set a valid `python` / `codex` path and reload the bridge. The legacy manual MCP setup still uses `TWINRELAY_DSH_HOME` and `DSH_BRIDGE_CODEX`.
- **同时看到两套工具 / Two copies of the tools.** 禁用或删除旧的手动 `codex_messenger` MCP 服务器，保留原生 **TwinRelay bridge**；旧条目可能还写死已经消失的 Codex 版本路径。 Disable or remove the manual `codex_messenger` MCP server and keep the native bundle; that legacy row may still pin a deleted Codex version path.
- **诊断正常但派单失败 / Diagnostics pass, but delegation fails.** 工具错误现在会附带 Codex CLI 的有界错误摘要（不回显任务正文）；据此检查目标应用登录、网络、账户用量或本地权限。 The tool error now includes a bounded Codex CLI diagnostic summary without echoing the prompt; use it to check the target app’s login, connectivity, usage limits, or local permissions.
- **卸载 / Uninstall.** 先运行 `./Install-TwinRelayDshDesktop.ps1 -Remove` 移除原生侧栏连接配置，再在 DSH 的 **Plugins** 中禁用或移除 **TwinRelay bridge**，删除仍存在的旧 `codex_messenger` 配置，最后运行 `codex plugin remove deepseek-harness@local-dsh`。联动会话文件会保留。 Run `./Install-TwinRelayDshDesktop.ps1 -Remove` to remove the native connector configuration, disable or remove **TwinRelay bridge** in DSH, remove any remaining legacy `codex_messenger` server, then run `codex plugin remove deepseek-harness@local-dsh`. Linked conversation files are kept.

## 融合更新 · Integrated desktop tools

`1.6.0` 将 DSH 原生七项工具与同一个 TwinRelay 桥接合并使用。Pocket、Codex 和 DSH 继续共享已有联动会话。Windows 上，普通终端找不到 `codex.exe` 时会自动查找 Codex 桌面版附带的 CLI。手机新建会话可填写名称，方便在桌面侧栏认出它。

`1.6.0` uses the same bridge for all seven native DSH tools, the Codex plugin, and Pocket. Existing links remain usable. Pocket discovers the bundled Windows Codex Desktop CLI when it is absent from PATH, and an optional chat name makes new links easier to find in both sidebars.

若原生 DSH 插件与旧 `codex_messenger` 都显示，确认新工具可用后可在 DSH 设置中停用旧连接。正在运行的 Pocket 要重新启动才会加载新版网页。

If both native DSH tools and the legacy `codex_messenger` appear, you can disable the old connection after checking the native tools. Restart Pocket to load the new page.

## 许可 · License

TwinRelay 依照 **NANCL 2.0 — 非商业署名与 Claude 禁用许可**（2027-01-02 修订版）提供。许可允许个人学习、研究及其他非商业目的的使用、复制与完整未修改副本的免费分发，须保留 **zedeo7** 的署名；商业用途及衍生作品不在授权范围内；受保护材料不得直接或间接用于 Claude AI。许可第 7 条列明中国法律和国际条约依据，第 8 条允许在必要时无偿使用 Cantong Cipher 等合法加密手段维护许可权利。完整中英文条款见 [`LICENSE.md`](LICENSE.md)；中英文有歧义时以中文为准。第三方组件仍依各自许可证分发。

TwinRelay is provided under the **NANCL 2.0 — Noncommercial Attribution and No-Claude License** (revised 2027-01-02). Personal study, research and other noncommercial use, copying, and free redistribution of complete unmodified copies are permitted, with attribution to **zedeo7**; commercial use and derivative works are not licensed, and covered material may not be used with Claude AI directly or indirectly. Section 7 sets out its basis in PRC law and relevant international treaties, and Section 8 permits free use of Cantong Cipher and other lawful encryption means when necessary to protect license rights. See [`LICENSE.md`](LICENSE.md) for the full bilingual text; the Chinese text controls in case of ambiguity. Third-party components retain their own licenses.

## 开发与报告问题 · Development and reporting bugs

```powershell
python -m unittest discover -s tests
python scripts/package_release.py --output build/release
node --test tests/test_dsh_desktop.mjs tests/test_dsh_plugin.mjs tests/test_pocket_reader.mjs
```

测试覆盖桥接协议、递归保护、批量与对照错误、联动会话、Pocket、原生侧栏连接、DSH bundle 清单、Doctor、结构化错误、脱敏日志、多数据根、会话管理、Codex 原生会话纳入、假 Codex CLI 集成，以及发布 ZIP 校验。The tests cover the bridge protocol, recursion guard, batch and comparison failures, linked conversations, Pocket, the native sidebar connector, DSH bundle metadata, Doctor, structured errors, redacted logs, multi-root data, conversation management, Codex native-session adoption, fake Codex CLI integration, and release archive validation.

CI 位于 `.github/workflows/ci.yml`，在 Windows 上使用 Python 3.9/3.11 与 Node 22 运行测试、安装器语法检查和发布包构建；`v*` 标签由 `.github/workflows/release.yml` 校验版本并发布 ZIP 与 `SHA256SUMS.txt`。GitHub Actions runs the Windows matrix, installer syntax checks, and release packaging in `.github/workflows/ci.yml`; tags matching `v*` are verified and published as ZIP plus `SHA256SUMS.txt` by `.github/workflows/release.yml`.

提交 GitHub Issue 时，请附 Windows、Python、Codex、DSH 版本和可公开的错误信息。请勿附任务正文、凭据或私有目录内容。

When filing a GitHub Issue, include Windows, Python, Codex, and DSH versions plus a sanitized error message. Omit task content, credentials, and private directory contents.
