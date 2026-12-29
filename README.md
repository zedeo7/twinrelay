<p align="center"><img src="plugins/deepseek-harness/assets/twinrelay.svg" width="96" height="96" alt="TwinRelay logo"></p>

# 双栖信使 · TwinRelay

在 Windows 上连接 Codex 和 DeepSeek Harness（DSH）。两边都可以发起只读任务、并行派单、自动收回结果。

Connect Codex and DeepSeek Harness (DSH) on Windows. Either agent can delegate read-only tasks, run them in parallel, and get the answers back automatically.

## 安装 · Install

需要 Windows x64、Python 3.9+，以及已安装并登录的 Codex CLI 和 DSH 桌面版。先在两个应用里各试一次普通对话。

Requires Windows x64, Python 3.9+, a signed-in Codex CLI, and a signed-in DSH desktop app. Verify that both apps can answer a normal prompt before installing.

1. **下载 / Download.** 从 [GitHub Releases](https://github.com/zedeo7/twinrelay/releases) 下载 Windows ZIP，解压到长期保留的目录。 Download the Windows ZIP and extract it to a permanent directory.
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

预览与诊断在本机运行。派单时，任务及目标代理使用的上下文可能发往对应模型服务，并产生账户用量。双端对照会向两个模型服务各发一份任务。批量和对照结果会保留单项错误，任务超时为 100 秒。

Preview and diagnostics run locally. Delegation can send your prompt and context used by the target agent to its model provider and incur usage. Comparison sends the same task to both providers. Independent failures are preserved. Each task has a 100-second timeout.

桥接以只读模式启动目标代理，空工作区使用临时目录。指定的工作区是起始目录，不能当作文件读取边界。已转交的任务不能通过桥接再次派单。

Target agents are launched in read-only mode. Without a workspace, they start in a temporary directory. An explicit workspace is a starting directory, not a file-read boundary. Delegated tasks are blocked from relaying through the bridge again.

## 排查与卸载 · Troubleshoot and uninstall

- **看不到工具 / Tools missing.** 新开会话；DSH 添加反向配置后若没生效，重启 DSH。 Start a new session; restart DSH if its MCP settings have not loaded.
- **找不到程序 / Executable not found.** 自定义安装可将 `TWINRELAY_DSH_HOME` 指向 DSH 安装目录，将 `DSH_BRIDGE_CODEX` 指向 `codex.exe`。 Set `TWINRELAY_DSH_HOME` to the DSH installation directory or `DSH_BRIDGE_CODEX` to `codex.exe` for non-default installs.
- **诊断正常但派单失败 / Diagnostics pass, but delegation fails.** 检查目标应用登录、网络与账户用量。 Check the target app’s login, connectivity, and usage limits.
- **卸载 / Uninstall.** 移除 DSH 的 `codex_messenger`，然后运行 `codex plugin remove deepseek-harness@local-dsh`。 Remove the DSH server and then run the Codex uninstall command.

## 开发与报告问题 · Development and reporting bugs

```powershell
python -m unittest discover -s tests
```

提交 GitHub Issue 时，请附 Windows、Python、Codex、DSH 版本和可公开的错误信息。请勿附任务正文、凭据或私有目录内容。

When filing a GitHub Issue, include Windows, Python, Codex and DSH versions plus a sanitized error message. Omit task content, credentials, and private directory contents.
