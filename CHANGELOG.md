# Unreleased

- Relicensed TwinRelay under NANCL 2.0 — Noncommercial Attribution and No-Claude License (revised 2027-01-02). Added the root LICENSE.md, copies in both plugin directories, a README license section, and a license section in the DSH bundle README.
- Reformatted the NANCL 2.0 license into a standardized legal layout with an acceptance preamble, definitions 1.8–1.11, Section 9 (General Provisions), closing heading and application appendix, while retaining all existing clauses.

# TwinRelay 1.7.0 / 双栖信使 1.7.0

- 双端统一新增 11 项工具：`doctor`、`update_conversation`、`link_conversation`、`register_data_root`；DSH 原生端对应 `twinrelay_*`，Codex MCP 端使用无前缀名称，共用同一份桥接实现。
- `doctor` 检查 Python、Codex 自动发现与失效配置、DSH 宿主、注册数据根、损坏记录、缺失工作区、重复原生会话、桌面连接器和最近失败；不调用模型，不返回任务或回答正文。
- Codex 派单错误现在包含结构化 `error.code`、`retryable` 和可用的 `retryHint`，错误详情会过滤任务/会话预览行。桥接新增脱敏、轮转的本地诊断日志 `bridge.jsonl`，可用 `TWINRELAY_DISABLE_LOG=1` 关闭。
- 多数据根：显式注册或注销数据根，`conversation_info` 支持 `scope=current|all` 和 `include_archived`；自定义 `TWINRELAY_DATA_HOME` 在创建联动或纳入会话时自动登记，不会扫描未授权目录。
- 会话管理：支持修改标签、软归档/恢复；归档不删除文件或原生历史。`link_conversation` 可基于本机 Codex 会话元数据校验工作区和重复占用，将已有 Codex 原生会话纳入联动，默认不复制历史；DSH 原生会话纳入暂未开放，仍通过首轮联动创建。
- 安装器支持 `-Component Both|Codex|Dsh`，并新增 `Install-TwinRelayCodex.ps1`、`Install-TwinRelayDsh.ps1` 两端独立安装入口；DSH 配置/健康状态通过 Doctor 工具查看，未新增需要宿主私有依赖的页面。
- 工程保障：新增 Windows 本地 CI 入口 `scripts/ci.ps1`、假 Codex CLI 夹具（成功、额度、登录、占用、沙箱、超时）、版本/双桥接一致性检查，以及可安装 ZIP 与 SHA256SUMS 打包脚本。GitHub Actions 工作流文件保存在本地 `feature/ci-workflow` 分支，需令牌具备 `workflow` scope 后推送启用。

# TwinRelay 1.6.1 / 双栖信使 1.6.1

- Codex 路径自动发现：失效的 `DSH_BRIDGE_CODEX` / `twinrelay.local.json` 路径不再阻断派单，会回退到 `PATH` 和 Codex Desktop 最新的版本目录。连接状态会报告实际采用的可执行文件、来源、失效配置和候选版本。
- `conversation_info` 现在可省略 `conversation_id` 列出所有联动会话，也可按工作区片段筛选，或直接用联动记录里的 Codex / DSH 原生会话 ID 反查；普通未联动会话会得到可操作的错误说明。列表只返回元数据，不包含任务或答复正文。
- 同步桥接修复：Codex 链接、长答复保留上限、桌面端长响应读取和首次联动标题更新。
- Codex CLI 失败时返回有界的错误摘要，过滤 user/assistant 等会话预览行，便于区分账号额度、登录和本地权限问题，同时不在错误中回显任务正文。

# TwinRelay 1.6.0

- Pocket can start the official DSH Web host or link to a separately configured DSH Web endpoint. The native frontend opens in its own tab with DSH authentication.
- Promotes the tested native sidebars, mobile reader, shared conversation names, and desktop Codex CLI discovery from the preview branch.
- Native DSH Web is tested locally and on LAN with a phone-sized browser. Public Pocket HTTPS remains unverified.

# TwinRelay 1.6.0-preview.5

- Fall back to the desktop CLI when a previously configured Codex executable is no longer available.
- Save a new Codex thread title independently of assigning it to a native sidebar section.

# TwinRelay 1.6.0-preview.4

- Windows Codex Desktop CLI discovery outside PATH; Pocket chat naming and native Codex links in linked conversation results.

- Mobile work reader formats Markdown tables, code, headings and lists, preserving up to 24,000 characters in new answer records. Public HTTPS verification remains pending.

# Native sidebar preview base / 原生侧栏预览基线

- Native DSH workspace creation, named and pinned chats, and Pocket continuation through the same desktop Host.
- A persistent Codex TwinRelay sidebar section on supported App Server builds.
- Completed native desktop text turns from both agents appear in Pocket and are cached locally.
- Pocket conversation picker and temporary HTTPS access with workspace-scoped authentication.
- Pocket reports a busy Codex Desktop writer instead of starting a competing writer.

# TwinRelay 1.5.0

- Added TwinRelay Pocket, a mobile web console for sending read-only tasks to Codex and DSH and continuing a shared conversation ID.
- Added LAN access, temporary Cloudflare Quick Tunnels, and support for a fixed hostname protected by Cloudflare Access.
- Added a Windows Pocket launcher.

# TwinRelay 1.4.0 / 双栖信使 1.4.0

- Persistent relay conversations with a shared, optionally generated workspace and one native session per engine.
- 同一个联动 ID 可在 Codex 与 DSH 两侧使用，自动交接最近的对端任务和答复。
- Local session lookup and per-conversation locking to prevent overlapping turns.

# TwinRelay 1.3.0 / 双栖信使 1.3.0

- 双端对照：让 Codex 和 DSH 对同一个问题独立作答。 Compare independent answers from Codex and DSH.
- 派单预览：调用模型之前确认目标、工作目录和超时。 Preview the destination, work directory, and timeout before calling a model.
- 新图标、逐节中英对照 README、Windows 安装包。 New icon, paired bilingual README, and Windows package.
