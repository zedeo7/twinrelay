# Unreleased

- Relicensed TwinRelay under NANCL 2.0 — Noncommercial Attribution and No-Claude License (revised 2027-01-02). Added the root LICENSE.md, copies in both plugin directories, a README license section, and a license section in the DSH bundle README.

# TwinRelay 1.6.0

- Pocket can start the official DSH Web host or link to a separately configured DSH Web endpoint. The native frontend opens in its own tab with DSH authentication.
- Promotes the tested native sidebars, mobile reader, shared conversation names, and desktop Codex CLI discovery from the preview branch.
- Native DSH Web is tested locally and on LAN with a phone-sized browser. Public Pocket HTTPS remains unverified.

# TwinRelay 1.6.0-preview.5

- Fall back to the desktop CLI when a previously configured Codex executable is no longer available.
- Save a new Codex thread title independently of assigning it to a native sidebar section.

# TwinRelay 1.6.0-preview.4

- 新增原生 DSH 插件 `plugins/dsh-twinrelay`，直接提供七项 TwinRelay 工具：派单、批量、双端对照、联动会话、联动会话查询、预览和连接状态，无需手动配置 MCP。 Add a native DSH bundle exposing all seven TwinRelay tools without manual MCP setup.
- 安装器现在一次安装 Codex 插件、DSH bundle 和 DSH 桌面连接器，并避免同时写入旧版反向 MCP。桥接增加单次 JSON 调用入口，并把 DSH 沙箱内的临时文件放入会话工作区。 The installer now sets up the Codex plugin, DSH bundle, and Desktop connector together while avoiding a duplicate legacy reverse MCP row; the bridge adds a single-call JSON entry and places temporary files inside the session workspace.
- 原生 DSH 工具沿用上游的原生侧栏同步、联动会话和 Pocket 功能。 The native DSH tools retain the upstream native-sidebar sync, linked conversations, and Pocket behavior.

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
