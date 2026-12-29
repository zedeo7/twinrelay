from __future__ import annotations

import argparse
import json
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
from uuid import UUID

from dsh_mcp import conversation_dir, data_root, linked_turns, relay_message

ROOT = Path(__file__).resolve().parent

STATE = {"running": False, "events": [], "thread_id": None, "error": None, "done": False}
LOCK = threading.Lock()
TOKEN = ""
COOKIE_TOKEN = ""
PUBLIC_ORIGIN = None
INCLUDE_MANAGED = False




def add_event(event):
    with LOCK:
        STATE["events"].append(event)
        STATE["events"] = STATE["events"][-500:]


def visible_record(directory):
    """Limit Pocket to its configured workspace and optional TwinRelay-created folders."""
    try:
        if directory.is_symlink():
            return None
        record = json.loads((directory / "conversation.json").read_text(encoding="utf-8"))
        if record["conversationId"] != directory.name or not isinstance(record["turns"], list) or not isinstance(record["sessions"], dict):
            return None
        workspace = Path(record["workspace"]).resolve()
        managed = (
            INCLUDE_MANAGED and not (directory / "workspace").is_symlink()
            and workspace == directory.resolve() / "workspace"
        )
        if workspace == PROJECT_DIR or managed:
            return record
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def record_for(identity):
    try:
        return visible_record(conversation_dir(identity))
    except (TypeError, ValueError, AttributeError):
        return None


def public_record(record):
    turns = record["turns"]
    label = record.get("label") or (turns[0]["task"][:72] if turns else record["conversationId"][:8])
    codex_link = None
    if codex_id := record["sessions"].get("codex"):
        try:
            codex_link = f"codex://threads/{UUID(codex_id)}"
        except (AttributeError, TypeError, ValueError):
            pass
    return {
        "id": record["conversationId"], "title": label, "turnCount": record["turnCount"],
        "updatedAt": turns[-1]["at"] if turns else "", "codexLink": codex_link,
        "agents": list(record["sessions"]),
    }


def catalog():
    records = []
    try:
        for directory in data_root().iterdir():
            if directory.is_symlink():
                continue
            if record := visible_record(directory):
                records.append(public_record(record))
    except FileNotFoundError:
        pass
    return sorted(records, key=lambda item: item["updatedAt"], reverse=True)[:100]


def run_relay(prompt, conversation_id, target, workspace, label):
    try:
        answer = relay_message(
            task=prompt,
            workspace=str(workspace),
            label=label,
            conversation_id=conversation_id,
            target=target,
        )
        details = answer.get("structuredContent") or {}
        with LOCK:
            STATE["thread_id"] = details.get("conversationId") or conversation_id
        if answer["isError"]:
            message = details.get("text") or answer["content"][0]["text"]
            with LOCK:
                STATE["error"] = str(message)[:12000]
        else:
            add_event({"type": target, "text": details["text"]})
    except Exception:
        with LOCK:
            STATE["error"] = "联动任务失败，请检查电脑上的 TwinRelay 配置。"
    finally:
        with LOCK:
            STATE.update(running=False, done=True)


class Handler(BaseHTTPRequestHandler):
    server_version = "TwinRelayPocket/1.6"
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
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'")
        for key, value in (extra_headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def authed(self):
        cookie = self.headers.get("Cookie", "")
        return any(secrets.compare_digest(part.strip().encode(), f"bridge={COOKIE_TOKEN}".encode())
                   for part in cookie.split(";"))

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            self.reply(200, (ROOT / "pocket.html").read_bytes(), "text/html; charset=utf-8")
        elif path.startswith("/api/"):
            if not self.authed():
                self.reply(401, {"error": "请先输入电脑终端显示的访问口令。"})
                return
            if path == "/api/state":
                with LOCK:
                    snapshot = dict(STATE)
                self.reply(200, snapshot)
            elif path == "/api/conversations":
                self.reply(200, {"conversations": catalog()})
            elif path.startswith("/api/conversations/"):
                record = record_for(path.rsplit("/", 1)[-1])
                if record:
                    self.reply(200, {**public_record(record), "turns": linked_turns(record)})
                else:
                    self.reply(404, {"error": "会话不存在或超出此入口的工作区范围。"})
            else:
                self.reply(404, {"error": "not found"})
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
            self.reply(200, {"ok": True}, extra_headers={"Set-Cookie": f"bridge={COOKIE_TOKEN}; HttpOnly; SameSite=Strict; Path=/; Max-Age=86400" + ("; Secure" if PUBLIC_ORIGIN else "")})
            return
        if not self.authed():
            self.reply(401, {"error": "尚未登录。"})
            return
        if path != "/api/run":
            self.reply(404, {"error": "not found"})
            return
        prompt = data.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 12000:
            self.reply(400, {"error": "请输入任务（最多 12000 个字符）。"})
            return
        target = data.get("target")
        conversation_id = data.get("conversation_id")
        label = data.get("label")
        if target not in ("codex", "deepseek-harness") or (
            conversation_id is not None and not isinstance(conversation_id, str)
        ) or (label is not None and (not isinstance(label, str) or len(label) > 80)):
            self.reply(400, {"error": "请求参数不正确。"})
            return
        workspace = PROJECT_DIR
        if conversation_id is not None:
            record = record_for(conversation_id)
            if record is None:
                self.reply(404, {"error": "会话不存在或超出此入口的工作区范围。"})
                return
            conversation_id = record["conversationId"]
            workspace = Path(record["workspace"])
        with LOCK:
            busy = STATE["running"]
            if not busy:
                STATE.update(running=True, events=[], thread_id=conversation_id, error=None, done=False)
        if busy:
            self.reply(409, {"error": "当前任务仍在运行。"})
            return
        threading.Thread(target=run_relay, args=(prompt.strip(), conversation_id, target, workspace, label),
                         daemon=True).start()
        self.reply(202, {"ok": True})


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 16


def start_quick_tunnel(executable, port):
    process = subprocess.Popen(
        [executable, "tunnel", "--url", f"http://127.0.0.1:{port}"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        encoding="utf-8", errors="replace",
    )
    ready = threading.Event()
    startup = {"url": None, "registered": False, "error": None}

    def collect_startup():
        for line in process.stdout:
            if match := re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line):
                startup["url"] = match.group()
            if "Registered tunnel connection" in line:
                startup["registered"] = True
            if "Unable to establish connection with Cloudflare edge" in line or "dial tcp" in line:
                startup["error"] = "Cloudflare edge connection failed"
            if startup["url"] and startup["registered"]:
                ready.set()

    threading.Thread(target=collect_startup, daemon=True).start()
    deadline = time.monotonic() + 45
    try:
        while process.poll() is None and time.monotonic() < deadline:
            if ready.wait(timeout=0.25):
                return process, startup["url"]
        if startup["url"]:
            raise RuntimeError("Cloudflare issued a hostname but the tunnel did not connect. "
                               + (startup["error"] or "Check outbound Cloudflare Tunnel connectivity."))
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
    global TOKEN, COOKIE_TOKEN, PUBLIC_ORIGIN, PROJECT_DIR, INCLUDE_MANAGED
    parser = argparse.ArgumentParser(description="手机浏览器用的 Codex 本机网页桥接器")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--quick-tunnel", action="store_true", help="Start a temporary Cloudflare HTTPS tunnel")
    modes.add_argument("--lan", action="store_true", help="允许同一局域网设备访问；仅在可信网络使用")
    modes.add_argument("--public-url", help="Cloudflare Access protected HTTPS origin")
    parser.add_argument("--workspace", type=Path, required=True, help="TwinRelay workspace directory")
    parser.add_argument("--cloudflared", help="Path to cloudflared.exe")
    parser.add_argument("--include-managed", action="store_true",
                        help="Also show conversation workspaces created by TwinRelay")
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
    INCLUDE_MANAGED = args.include_managed
    TOKEN = secrets.token_urlsafe(24)
    COOKIE_TOKEN = secrets.token_urlsafe(32)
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
    print("访问地址：" + (PUBLIC_ORIGIN or f"http://127.0.0.1:{port}"), flush=True)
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
