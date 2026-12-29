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

## 五个工具 · Five tools

| MCP tool | 中文 | English |
| --- | --- | --- |
| `run_task` | 把一项任务交给另一端，并接收答复。 | Send one task to the other agent and get its final answer. |
| `run_batch` | 同时派发最多三项独立任务，按提交顺序回传，可为每项加标签。 | Run up to three independent tasks concurrently; results preserve input order and optional labels. |
| `compare_answers` | 把同一个问题并行发给两边，分别回传答案，保留分歧。 | Send the same question to both agents and keep their answers separate. |
| `preview_task` | 在调用模型之前，查看目的端、工作目录和超时设置。 | Preview the destination, starting directory, and timeout without contacting a model. |
| `connection_status` | 检查能否找到本地程序，不请求模型。 | Check local executable discovery without calling a model. |

在 Codex 中说「用双栖信使，把 README 和安装脚本分开交给 DSH 审阅」。在 DSH 中说「用 codex_messenger 请 Codex 对这段文档提修改意见」。想看两边的独立答案时，明确说「让两边各做一遍，列出分歧」。

In Codex, ask TwinRelay to send separate README and installer reviews to DSH. In DSH, ask `codex_messenger` to get a Codex review. For a second opinion, explicitly ask for independent answers from both engines.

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
