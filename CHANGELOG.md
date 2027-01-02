# Unreleased

- Relicensed TwinRelay under NANCL 2.0 — Noncommercial Attribution and No-Claude License (revised 2027-01-02). Added the root LICENSE.md, copies in both plugin directories, a README license section, and a license section in the DSH bundle README.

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
