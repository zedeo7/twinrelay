# 未发布 / Unreleased

- 新增原生 DSH 插件 `plugins/dsh-twinrelay`，直接提供七项 TwinRelay 工具：派单、批量、双端对照、联动会话、联动会话查询、预览和连接状态，无需手动配置 MCP。 Add a native DSH bundle exposing all seven TwinRelay tools without manual MCP setup.
- 安装器现在一次安装 Codex 插件和 DSH bundle；桥接增加单次 JSON 调用入口，并把 DSH 沙箱内的临时文件放入会话工作区。 The installer now sets up both the Codex plugin and the DSH bundle; the bridge adds a single-call JSON entry and places DSH sandbox temporary files in the session workspace.
- 可选联动会话与 Pocket 手机网页沿用上游 1.4.0 / 1.5.0 的实现，原生 DSH 工具同样支持联动 ID。 Optional linked conversations and TwinRelay Pocket keep the upstream 1.4.0 / 1.5.0 behavior, and the native DSH tools support linked conversation IDs too.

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
