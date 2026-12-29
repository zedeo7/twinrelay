<p align="center"><img src="plugins/deepseek-harness/assets/twinrelay.svg" width="96" height="96" alt="TwinRelay logo"></p>

# 双栖信使 · TwinRelay

> **预览分支 / Preview branch. 公网 HTTPS 尚未验证通过 / Public HTTPS validation is pending.**
> 桌面侧栏和本机手机尺寸浏览器已经通过验证。用真实手机测试请看 [手机手把手教程](./PHONE-TEST.md)。
> Native sidebars and local mobile-width testing passed. Follow the [phone test guide](./PHONE-TEST.md) to verify public access on a real phone.


在 Windows 上连接 Codex 和 DeepSeek Harness（DSH）。两边都可以发起只读任务、并行派单、自动收回结果。

Connect Codex and DeepSeek Harness (DSH) on Windows. Either agent can delegate read-only tasks, run them in parallel, and get the answers back automatically.

## 安装 · Install

需要 Windows x64、Python 3.9+，以及已安装并登录的 Codex CLI 和 DSH 桌面版。先在两个应用里各试一次普通对话。

Requires Windows x64, Python 3.9+, a signed-in Codex CLI, and a signed-in DSH desktop app. Verify that both apps can answer a normal prompt before installing.

1. **下载 / Download.** 从本预览分支点 **Code → Download ZIP**，解压到长期保留的目录。 Choose **Code → Download ZIP** from this preview branch and extract it to a permanent directory.
2. **Codex → DSH.** 在解压目录运行 `./Install-TwinRelay.ps1`，然后新开一个 Codex 会话。 Run the installer from the extracted directory and open a new Codex session.
3. **DSH → Codex.** 在 DSH 的 MCP 设置中新增 stdio 服务器 `codex_messenger`，填入安装脚本输出的命令、参数和环境变量。 Add a local stdio server named `codex_messenger` in DSH using the command, arguments, and environment printed by the installer.

如需手动安装，在解压目录运行下列命令。只生成反向设置时运行 `./Install-TwinRelay.ps1 -PrintReverseConfig`。

For manual installation, run the commands below from the extracted folder. To print the reverse settings by themselves, run `./Install-TwinRelay.ps1 -PrintReverseConfig`.

```powershell
codex plugin marketplace add .
codex plugin add deepseek-harness@local-dsh
```

## 工具 · Tools

| MCP tool | 中文 | English |
| --- | --- | --- |
| `run_task` | 把一项任务交给另一端，并接收答复。 | Send one task to the other agent and get its final answer. |
| `run_batch` | 同时派发最多三项独立任务，按提交顺序回传，可为每项加标签。 | Run up to three independent tasks concurrently; results preserve input order and optional labels. |
| `compare_answers` | 把同一个问题并行发给两边，分别回传答案，保留分歧。 | Send the same question to both agents and keep their answers separate. |
| `preview_task` | 在调用模型之前，查看目的端、工作目录和超时设置。 | Preview the destination, starting directory, and timeout without contacting a model. |
| `relay_message` | 新建或续接联动会话。 | Start or continue a linked conversation. |
| `conversation_info` | 查看联动工作区和会话编号。 | Inspect a link's workspace and session IDs locally. |
| `connection_status` | 检查能否找到本地程序，不请求模型。 | Check local executable discovery without calling a model. |

在 Codex 中说「用双栖信使，把 README 和安装脚本分开交给 DSH 审阅」。在 DSH 中说「用 codex_messenger 请 Codex 对这段文档提修改意见」。想看两边的独立答案时，明确说「让两边各做一遍，列出分歧」。

In Codex, ask TwinRelay to send separate README and installer reviews to DSH. In DSH, ask `codex_messenger` to get a Codex review. For a second opinion, explicitly ask for independent answers from both engines.

## 联动会话 · Linked conversations

需要多轮协作时，用 `relay_message` 发起联动会话。省略 `conversation_id` 会新建联动 ID；同时省略工作目录会自动建一个空目录。也可以在首轮给出已有目录的绝对路径。接收端第一次收到消息时创建自己的原生会话，之后用同一个联动 ID 就会续接。

Use `relay_message` for multi-turn collaboration. Omit `conversation_id` to create a link. An empty workspace is created automatically unless you provide an existing absolute path on the first turn. The receiving agent creates its native session on demand; later turns reuse that session.

例如，在 Codex 里说「新建联动会话，让 DSH 起草测试方案，把联动 ID 给我」。再到 DSH 里说「用这个联动 ID 请 Codex 审阅刚才的方案」。把同一个 ID 带回 Codex，可以继续请 DSH 修订。未指定 `target` 时，默认把任务交给另一端。

For example, ask Codex to start a linked conversation and have DSH draft a test plan. In DSH, use the same link ID to get a Codex review. Back in Codex, reuse the ID to ask DSH for revisions. The default target is the other agent.

- `conversation_info` 在本机查看联动目录、两个原生会话 ID 和轮次，无需调用模型。 It shows the workspace, native session IDs and turn count without a model request.
- 两端使用同一个目录。每轮只交接上次接收之后最多三条对端的任务和答复片段，已有的本端上下文由原生会话保留。 Both agents use the same directory. Each turn sends up to three bounded request-and-answer excerpts from the other agent since the target last participated; the target retains its own history natively.
- 联动记录默认在 `%LOCALAPPDATA%\TwinRelay\conversations`，可用 `TWINRELAY_DATA_HOME` 自定义根目录。两边须指向同一位置。原生会话由各自的 CLI 持久化。启用下面的原生侧栏连接后，Pocket 会同步已联动聊天里完成的文本问答。 Relay records default to `%LOCALAPPDATA%\TwinRelay\conversations`. Set the same `TWINRELAY_DATA_HOME` on both sides to override the root. Each CLI persists its native session. With native integration enabled, Pocket mirrors completed text turns only from linked desktop chats.
- 任务以只读权限运行。交接片段可能发给另一侧的模型服务，只为可跨服务共享的内容使用联动会话。 Tasks run read-only. Handoff excerpts may be sent to the other provider, so use a link only for material you intend to share across providers.


## 原生侧栏与同步 · Native sidebars and sync

安装器在检测到 DSH 桌面配置时会接入 TwinRelay Host 连接器。已装旧版的用户可以单独运行 `./Install-TwinRelayDshDesktop.ps1`。如果桌面端未热加载，退出并重新打开 DSH。新联动会话首次发给 DSH 时，会在 DSH 中登记工作区、建立并置顶原生会话。在支持本地 App Server 分组操作的 Codex 版本，首次发给 Codex 则会进入 **TwinRelay** 侧栏分组。

The installer adds the TwinRelay host connector when it finds a DSH Desktop profile. Existing installations can run `./Install-TwinRelayDshDesktop.ps1` separately. Restart DSH if it does not hot-load the connector. The first linked DSH turn registers its workspace and pins a native chat. On Codex builds that support local App Server section operations, the first linked Codex turn is added to the **TwinRelay** sidebar section.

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



## 数据与权限 · Data and permissions

预览与诊断在本机运行。派单时，任务及目标代理使用的上下文可能发往对应模型服务，并产生账户用量。双端对照会向两个模型服务各发一份任务。批量和对照结果会保留单项错误，任务超时为 100 秒。

Preview and diagnostics run locally. Delegation can send your prompt and context used by the target agent to its model provider and incur usage. Comparison sends the same task to both providers. Independent failures are preserved. Each task has a 100-second timeout.

桥接以只读模式启动目标代理，空工作区使用临时目录。指定的工作区是起始目录，不能当作文件读取边界。已转交的任务不能通过桥接再次派单。

Target agents are launched in read-only mode. Without a workspace, they start in a temporary directory. An explicit workspace is a starting directory, not a file-read boundary. Delegated tasks are blocked from relaying through the bridge again.

## 排查与卸载 · Troubleshoot and uninstall

- **看不到工具 / Tools missing.** 新开会话；DSH 添加反向配置后若没生效，重启 DSH。 Start a new session; restart DSH if its MCP settings have not loaded.
- **找不到程序 / Executable not found.** 自定义安装可将 `TWINRELAY_DSH_HOME` 指向 DSH 安装目录，将 `DSH_BRIDGE_CODEX` 指向 `codex.exe`。 Set `TWINRELAY_DSH_HOME` to the DSH installation directory or `DSH_BRIDGE_CODEX` to `codex.exe` for non-default installs.
- **诊断正常但派单失败 / Diagnostics pass, but delegation fails.** 检查目标应用登录、网络与账户用量。 Check the target app’s login, connectivity, and usage limits.
- **卸载 / Uninstall.** 先运行 `./Install-TwinRelayDshDesktop.ps1 -Remove` 移除原生连接配置，再移除手动添加的 DSH MCP 服务器并运行 `codex plugin remove deepseek-harness@local-dsh`。 Run `./Install-TwinRelayDshDesktop.ps1 -Remove` to remove the native connector configuration, remove any manually added DSH MCP server, then run the Codex uninstall command. Linked conversation files are kept.

## 开发与报告问题 · Development and reporting bugs

```powershell
python -m unittest discover -s tests
node --test tests/test_dsh_desktop.mjs
```

提交 GitHub Issue 时，请附 Windows、Python、Codex、DSH 版本和可公开的错误信息。请勿附任务正文、凭据或私有目录内容。

When filing a GitHub Issue, include Windows, Python, Codex and DSH versions plus a sanitized error message. Omit task content, credentials, and private directory contents.
