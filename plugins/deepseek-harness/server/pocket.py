from __future__ import annotations

import argparse
import json
import queue
import re
import secrets
import shutil
import socket
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from dsh_mcp import relay_message

ROOT = Path(__file__).resolve().parent

STATE = {"running": False, "events": [], "thread_id": None, "error": None, "done": False}
LOCK = threading.Lock()
TOKEN = ""
PUBLIC_ORIGIN = None




def add_event(event):
    with LOCK:
        STATE["events"].append(event)
        STATE["events"] = STATE["events"][-500:]


def run_relay(prompt, conversation_id, target):
    try:
        answer = relay_message(
            task=prompt,
            workspace=str(PROJECT_DIR),
            conversation_id=conversation_id,
            target=target,
        )
        details = answer.get("structuredContent") or {}
        if answer["isError"]:
            message = details.get("text") or answer["content"][0]["text"]
            with LOCK:
                STATE["error"] = str(message)[:12000]
        else:
            add_event({"type": target, "text": details["text"]})
            with LOCK:
                STATE["thread_id"] = details["conversationId"]
    except Exception:
        with LOCK:
            STATE["error"] = "联动任务失败，请检查电脑上的 TwinRelay 配置。"
    finally:
        with LOCK:
            STATE.update(running=False, done=True)


class Handler(BaseHTTPRequestHandler):
    server_version = "TwinRelayPocket/1.5"
    timeout = 10

    def log_message(self, fmt, *args):
        print("[web] " + (fmt % args))

    def reply(self, status, data, content_type="application/json; charset=utf-8", extra_headers=None):
        body = data if isinstance(data, bytes) else (json.dumps(data, ensure_ascii=False).encode() if content_type.startswith("application/json") else data.encode())
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'")
        for key, value in (extra_headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def authed(self):
        cookie = self.headers.get("Cookie", "")
        return any(part.strip() == "bridge=" + TOKEN for part in cookie.split(";"))

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            self.reply(200, (ROOT / "pocket.html").read_bytes(), "text/html; charset=utf-8")
        elif path == "/api/state":
            if not self.authed():
                self.reply(401, {"error": "请先输入电脑终端显示的访问口令。"})
                return
            with LOCK:
                self.reply(200, dict(STATE))
        else:
            self.reply(404, {"error": "not found"})

    def do_POST(self):
        path = urlparse(self.path).path
        origin = PUBLIC_ORIGIN or ("http://" + self.headers.get("Host", ""))
        if self.headers.get("Origin") != origin or self.headers.get_content_type() != "application/json":
            self.reply(403, {"error": "请求来源不匹配。"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if not 0 < length <= 80000:
            self.reply(400, {"error": "请求长度不正确。"})
            return
        try:
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError("expected object")
        except Exception:
            self.reply(400, {"error": "请求格式不正确。"})
            return
        if path == "/api/login":
            if not secrets.compare_digest(str(data.get("token", "")).encode(), TOKEN.encode()):
                self.reply(401, {"error": "口令不正确。"})
                return
            self.reply(200, {"ok": True}, extra_headers={"Set-Cookie": f"bridge={TOKEN}; HttpOnly; SameSite=Strict; Path=/; Max-Age=86400" + ("; Secure" if PUBLIC_ORIGIN else "")})
            return
        if not self.authed():
            self.reply(401, {"error": "尚未登录。"})
            return
        if path != "/api/run":
            self.reply(404, {"error": "not found"})
            return
        prompt = str(data.get("prompt", "")).strip()
        if not prompt or len(prompt) > 12000:
            self.reply(400, {"error": "请输入任务（最多 12000 个字符）。"})
            return
        target = data.get("target")
        conversation_id = data.get("conversation_id")
        if target not in ("codex", "deepseek-harness") or (
            conversation_id is not None and not isinstance(conversation_id, str)
        ):
            self.reply(400, {"error": "请选择有效的代理和联动 ID。"})
            return
        with LOCK:
            if STATE["running"]:
                self.reply(409, {"error": "当前任务仍在运行。"})
                return
            if not conversation_id and data.get("continue", True):
                conversation_id = STATE["thread_id"]
            STATE.update(running=True, events=[], error=None, done=False)
        threading.Thread(target=run_relay, args=(prompt, conversation_id, target), daemon=True).start()
        self.reply(202, {"ok": True})


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 16


def start_quick_tunnel(executable, port):
    process = subprocess.Popen(
        [executable, "tunnel", "--protocol", "http2", "--url", f"http://127.0.0.1:{port}"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        encoding="utf-8", errors="replace",
    )
    urls = queue.Queue(maxsize=1)

    def collect_url():
        for line in process.stdout:
            match = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line)
            if match and urls.empty():
                urls.put_nowait(match.group())

    threading.Thread(target=collect_url, daemon=True).start()
    deadline = time.monotonic() + 45
    try:
        while process.poll() is None and time.monotonic() < deadline:
            try:
                return process, urls.get(timeout=0.5)
            except queue.Empty:
                continue
        raise RuntimeError("cloudflared did not provide a Quick Tunnel URL.")
    except BaseException:
        stop_tunnel(process)
        raise


def stop_tunnel(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def main():
    global TOKEN, PUBLIC_ORIGIN, PROJECT_DIR
    parser = argparse.ArgumentParser(description="手机浏览器用的 Codex 本机网页桥接器")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--quick-tunnel", action="store_true", help="Start a temporary Cloudflare HTTPS tunnel")
    modes.add_argument("--lan", action="store_true", help="允许同一局域网设备访问；仅在可信网络使用")
    modes.add_argument("--public-url", help="Cloudflare Access protected HTTPS origin")
    parser.add_argument("--workspace", type=Path, required=True, help="TwinRelay workspace directory")
    parser.add_argument("--cloudflared", help="Path to cloudflared.exe")
    parser.add_argument("--port", default=8765, type=int)
    args = parser.parse_args()
    if args.public_url:
        url = urlparse(args.public_url)
        if args.lan or url.scheme != "https" or not url.hostname or url.username or url.path not in ("", "/") or url.query or url.fragment:
            parser.error("--public-url requires an HTTPS origin and cannot be combined with --lan")
        PUBLIC_ORIGIN = f"https://{url.netloc}"
    PROJECT_DIR = args.workspace.resolve()
    if not PROJECT_DIR.is_dir():
        parser.error(f"Project directory does not exist: {PROJECT_DIR}")
    TOKEN = secrets.token_urlsafe(24)
    host = "0.0.0.0" if args.lan else "127.0.0.1"
    server = Server((host, args.port), Handler)
    port = server.server_port
    tunnel = None
    if args.quick_tunnel:
        executable = args.cloudflared or shutil.which("cloudflared")
        if not executable:
            parser.error("Install cloudflared or supply --cloudflared.")
        try:
            tunnel, PUBLIC_ORIGIN = start_quick_tunnel(executable, port)
        except (OSError, RuntimeError) as error:
            parser.error(str(error))
    print("Codex 手机网页桥接器已启动")
    print("项目目录：" + str(PROJECT_DIR))
    print("访问口令：" + TOKEN)
    print("访问地址：" + (PUBLIC_ORIGIN or f"http://127.0.0.1:{port}"))
    if args.lan:
        try:
            ip = socket.gethostbyname(socket.gethostname())
            print(f"手机打开：http://{ip}:{port}")
        except OSError:
            print("手机打开：http://电脑局域网IP:8765")
        print("按 Ctrl+C 停止服务。不要将端口转发到公网。")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if tunnel is not None:
            stop_tunnel(tunnel)


if __name__ == "__main__":
    main()
