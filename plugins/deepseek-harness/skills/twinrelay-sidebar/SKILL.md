---
name: twinrelay-sidebar
description: Continue and organize TwinRelay linked conversations in the Codex desktop sidebar. Use when the user asks to show, pin, or reopen a linked conversation in Codex.
---

Use the TwinRelay MCP tools to recover the linked conversation and its native Codex thread ID. A linked conversation ID and its native thread ID are different.

If the user asks to show the linked conversation in the Codex sidebar, and host desktop sidebar tools are available, move the native Codex thread to the pinned section through the host's sidebar tool. Verify it through the host's recent-thread list. Pin only the thread that the user requested. If the Codex session has not been created yet, explain that a first turn sent to Codex creates it.

Offer the documented `codex://threads/<native-thread-id>` desktop link when a native Codex thread exists. If desktop sidebar tools are absent, or the pin operation fails, provide the desktop link instead of claiming success. Do not substitute unrelated chats.

On a request to continue through TwinRelay, reuse the saved link ID with `relay_message` so the target gets the other agent's recent handoff context. Newly completed text turns in linked native sessions can sync back to Pocket. The DSH Desktop connector registers and pins its own linked sessions. Use Pocket for mobile browser access.
