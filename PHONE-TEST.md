# 手机手把手测试 · TwinRelay 1.6.0

> **公网 HTTPS 尚未验证通过。** 两个桌面端和本机手机尺寸浏览器已通过测试。下面是用真实手机补测公网的步骤。
>
> **Public HTTPS validation is pending.** Both native desktop integrations and local mobile-width testing passed. This guide is for a real-phone test over the internet.

## 1. 在电脑上准备

- 打开 **Codex** 和 **DeepSeek Harness（DSH）**，确认两个应用都已登录，整个测试期间保持电脑开机。
- **已安装 1.6.0 的电脑可以直接看第 2 步。** 换电脑时，从 [v1.6.0 Release](https://github.com/zedeo7/twinrelay/releases/tag/v1.6.0) 下载 Windows ZIP 并解压，在包含 `Install-TwinRelay.ps1` 的目录运行安装器。

## 2. 在电脑上启动手机网页

打开 Windows **PowerShell**。电脑上没有 `cloudflared` 时，先运行 `winget install --id Cloudflare.cloudflared -e`，装好后重开终端。

在 TwinRelay 文件夹里打开 PowerShell。复制下面三行粘贴进去，按回车：

```powershell
$test = Join-Path $env:USERPROFILE 'Documents\TwinRelay-Phone-Test'
New-Item -ItemType Directory -Force -Path $test | Out-Null
.\Start-TwinRelayPocket.ps1 -Workspace $test -Mode QuickTunnel
```

这个命令只开放新建的测试目录。终端打印 **访问地址**（应以 `https://` 开头）和 **访问口令** 后，保持窗口打开。口令只输入到网页里，不要发进聊天、截图或 GitHub。找不到 `cloudflared` 时，确认安装后已重开终端，或在启动命令末尾加 `-Cloudflared "C:\路径\cloudflared.exe"`。

### PowerShell 提示「禁止运行脚本」

不用修改执行策略。已经安装 Python 和 TwinRelay 的电脑，可以在同一个 PowerShell 窗口直接运行 Pocket 的 Python 入口。先确认当前位置是包含 `Start-TwinRelayPocket.ps1` 的文件夹，并把最后一个参数换成本机 `cloudflared.exe` 的路径；如果它已在 PATH 中，可以省略 `--cloudflared` 和后面的路径。

```powershell
$test = Join-Path $env:USERPROFILE 'Documents\TwinRelay-Phone-Test'
New-Item -ItemType Directory -Force -Path $test | Out-Null
python .\plugins\deepseek-harness\server\pocket.py --workspace $test --quick-tunnel --cloudflared "C:\path\to\cloudflared.exe"
```

在同一可信 Wi-Fi 上测试时，把 `--quick-tunnel --cloudflared "C:\path\to\cloudflared.exe"` 换成 `--lan`。公网验证状态不变。

## 3. 在手机上点选会话

1. **关掉手机 Wi-Fi，改用移动数据。** 用手机浏览器打开电脑显示的 HTTPS 地址，输入口令，点 **连接**。
2. 在 **联动会话** 选 **＋ 新会话**，接收方选 **DSH**，可以先填一个容易识别的会话名称，再输入「请只回复 DSH-手机测试」，点 **发送**。
3. 看到回复后刷新手机网页。在 **联动会话** 下拉框点回刚才那条，把接收方改为 **Codex**，输入「请只回复 Codex-手机测试」，点 **发送**。两条回复出现在同一条会话里，手机续聊就通过了。
4. 想验证桌面回传，可以回电脑分别从 DSH 左侧工作区和 Codex 左侧 **TwinRelay** 分组打开对应会话，发一条测试消息。等答复完成后刷新手机，看它是否出现。若 Codex 正持有线程写锁，请直接在已打开的 Codex 窗口发送，Pocket 仍可以读取答复。

完成后，在电脑的 PowerShell 窗口按 **Ctrl+C**，关闭网页和临时隧道。

## 4. 如果打不开

- HTTPS 打不开、证书报错或显示 502：记下错误文字，不要跳过证书警告。可以 Ctrl+C 后重跑一次，新地址和口令会变化。
- 想确认是不是只有公网有问题：手机连回电脑所在的可信 Wi-Fi，在原 PowerShell 窗口改跑 `.\Start-TwinRelayPocket.ps1 -Workspace $test -Mode LAN`，打开终端打印的局域网地址。能打开只表示同一 Wi-Fi 测试通过。
- 反馈时告诉我：**移动数据能否打开网页、DSH 和 Codex 是否都能回复、刷新后能否点回旧会话**。请省略访问口令和真实工作内容。

- **Codex CLI executable was not found**: TwinRelay discovers the Windows Codex Desktop CLI even when it is not on PATH. Restart Pocket after updating; for a custom installation, set `DSH_BRIDGE_CODEX` to the full executable path in the same terminal before launching Pocket.

## Codex 原生手机入口 · Official Codex mobile access

如果只想在手机看真实的 Codex 任务界面、文件改动和审批，在电脑 ChatGPT 应用打开 **设置 → 连接 → 控制此 Mac 或 PC → 设置**，用手机 ChatGPT 扫码配对，再打开 **Codex** 或 **Remote**。电脑需保持在线，手机和电脑需登录同一账户及工作区。这个官方入口独立于 Pocket 的临时 HTTPS。 [OpenAI 官方配对教程](https://learn.chatgpt.com/docs/remote-connections)

## 原生 DSH Web

先用同一 Wi-Fi 测试 [README 里的原生 DSH Web 启动步骤](./README.md#在-pocket-打开真正的-dsh-web--open-native-dsh-web-from-pocket)，在 Pocket 点「打开原生 DSH」。DSH 登录与 Pocket 口令独立。
