from __future__ import annotations

import argparse
from hashlib import sha256
import ipaddress
import os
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
from urllib.parse import parse_qs, urlparse, urlunparse

from dsh_mcp import (
    APP, CLI, codex_remote_search_name, codex_thread_link, conversation_dir, data_root,
    linked_turns, relay_message,
)

ROOT = Path(__file__).resolve().parent

STATE = {"running": False, "events": [], "thread_id": None, "error": None, "done": False, "project": None}
LOCK = threading.Lock()
TOKEN = ""
COOKIE_TOKEN = ""
PUBLIC_ORIGIN = None
INCLUDE_MANAGED = False
PROJECTS = {}
DSH_WEB_URL = None
DSH_WEB_PROCESS = None




def add_event(event):
    with LOCK:
        STATE["events"].append(event)
        STATE["events"] = STATE["events"][-500:]


def project_key(workspace):
    return sha256(os.path.normcase(str(workspace)).encode("utf-8")).hexdigest()[:24]


def configure_projects(workspace, extra_projects):
    allowed = {}
    for path in (workspace, *extra_projects):
        directory = path.resolve()
        if not directory.is_dir():
            raise ValueError(f"Project directory does not exist: {directory}")
        allowed[project_key(directory)] = directory
    return allowed


def project_directory(key=None):
    allowed = PROJECTS or {project_key(PROJECT_DIR): PROJECT_DIR}
    if key is None:
        key = next(iter(allowed))
    if not isinstance(key, str) or key not in allowed:
        raise ValueError("未配置此联动项目。")
    return key, allowed[key]


def project_options():
    allowed = PROJECTS or {project_key(PROJECT_DIR): PROJECT_DIR}
    seen = {}
    options = []
    for key, directory in allowed.items():
        name = directory.name or directory.anchor
        seen[name] = seen.get(name, 0) + 1
        label = name if seen[name] == 1 else f"{name} ({seen[name]})"
        options.append({"id": key, "name": label})
    return options


def visible_record(directory, project=None):
    """Limit Pocket to its configured workspace and optional TwinRelay-created folders."""
    try:
        if directory.is_symlink():
            return None
        record = json.loads((directory / "conversation.json").read_text(encoding="utf-8"))
        if record["conversationId"] != directory.name or not isinstance(record["turns"], list) or not isinstance(record["sessions"], dict):
            return None
        workspace = Path(record["workspace"]).resolve()
        selected = project if project is not None else PROJECT_DIR
        managed = (
            INCLUDE_MANAGED and selected == PROJECT_DIR and not (directory / "workspace").is_symlink()
            and workspace == directory.resolve() / "workspace"
        )
        if workspace == selected or managed:
            return record
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def record_for(identity, project=None):
    try:
        return visible_record(conversation_dir(identity), project)
    except (TypeError, ValueError, AttributeError):
        return None


def public_record(record):
    turns = record["turns"]
    label = record.get("label") or (turns[0]["task"][:72] if turns else record["conversationId"][:8])
    codex_link = codex_thread_link(record["sessions"].get("codex"))
    return {
        "id": record["conversationId"], "title": label, "turnCount": record["turnCount"],
        "updatedAt": turns[-1]["at"] if turns else "", "codexLink": codex_link,
        "agents": list(record["sessions"]),
    }


def catalog(project=None):
    records = []
    try:
        for directory in data_root().iterdir():
            if directory.is_symlink():
                continue
            if record := visible_record(directory, project):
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
        policy = "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'"
        # Only an authenticated Pocket document can frame the native frontend
        # started by this launcher. Configured external links stay top-level.
        frame = "'none'"
        if (content_type.startswith("text/html") and self.authed()
                and DSH_WEB_URL and DSH_WEB_PROCESS is not None and DSH_WEB_PROCESS.poll() is None):
            address = urlparse(DSH_WEB_URL)
            frame = f"{address.scheme}://{address.netloc}"
        self.send_header("Content-Security-Policy", f"{policy}; frame-src {frame}")
        for key, value in (extra_headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def authed(self):
        cookie = self.headers.get("Cookie", "")
        return any(secrets.compare_digest(part.strip().encode(), f"bridge={COOKIE_TOKEN}".encode())
                   for part in cookie.split(";"))

    def do_GET(self):
        request = urlparse(self.path)
        path = request.path
        if path == "/":
            self.reply(200, (ROOT / "pocket.html").read_bytes(), "text/html; charset=utf-8")
        elif path == "/assets/pocket_reader.mjs":
            self.reply(200, (ROOT / "pocket_reader.mjs").read_bytes(), "text/javascript; charset=utf-8")
        elif path.startswith("/api/"):
            if not self.authed():
                self.reply(401, {"error": "请先输入电脑终端显示的访问口令。"})
                return
            try:
                key, project = project_directory(parse_qs(request.query, keep_blank_values=True).get("project", [None])[0])
            except ValueError as error:
                self.reply(400, {"error": str(error)})
                return
            if path == "/api/state":
                with LOCK:
                    snapshot = dict(STATE)
                if snapshot["project"] != key:
                    snapshot.update(events=[], thread_id=None, error=None, done=False)
                snapshot["selectedProject"] = key
                snapshot["projects"] = project_options()
                if DSH_WEB_URL and (DSH_WEB_PROCESS is None or DSH_WEB_PROCESS.poll() is None):
                    snapshot["dshWebUrl"] = DSH_WEB_URL
                    snapshot["dshManaged"] = DSH_WEB_PROCESS is not None
                self.reply(200, snapshot)
            elif path == "/api/conversations":
                self.reply(200, {"conversations": catalog(project)})
            elif path.startswith("/api/conversations/"):
                record = record_for(path.rsplit("/", 1)[-1], project)
                if record:
                    turns = linked_turns(record)
                    self.reply(200, {
                        **public_record(record), "turns": turns,
                        "codexSearchName": codex_remote_search_name(record),
                    })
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
        try:
            key, project = project_directory(data.get("project"))
        except ValueError as error:
            self.reply(400, {"error": str(error)})
            return
        workspace = project
        if conversation_id is not None:
            record = record_for(conversation_id, project)
            if record is None:
                self.reply(404, {"error": "会话不存在或超出此入口的工作区范围。"})
                return
            conversation_id = record["conversationId"]
            workspace = Path(record["workspace"])
        with LOCK:
            busy = STATE["running"]
            if not busy:
                STATE.update(running=True, events=[], thread_id=conversation_id, error=None, done=False, project=key)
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


def native_web_url(value, *, public_pocket=False):
    try:
        url = urlparse(value)
        # Accessing .port also rejects malformed or out-of-range ports.
        port = url.port
    except ValueError:
        raise ValueError("Use an absolute DSH Web URL with a valid port.") from None
    if (url.scheme not in ("http", "https") or not url.hostname or port == 0 or url.username is not None
            or url.password is not None or url.query or url.fragment or url.params
            or any(ch.isspace() or ch == "\\" for ch in value)):
        raise ValueError("Use a clean HTTP(S) DSH Web URL without a login token or fragment.")
    if url.scheme == "http":
        if public_pocket:
            raise ValueError("A public Pocket may link only to an independently protected HTTPS DSH Web endpoint.")
        try:
            address = ipaddress.ip_address(url.hostname)
        except ValueError:
            address = None
        if url.hostname != "localhost" and (address is None or not (address.is_loopback or (
                isinstance(address, ipaddress.IPv4Address) and any(address in network for network in (
                    ipaddress.ip_network("10.0.0.0/8"), ipaddress.ip_network("172.16.0.0/12"),
                    ipaddress.ip_network("192.168.0.0/16")))))):
            raise ValueError("Plain HTTP DSH Web is limited to localhost or a private LAN address.")
    return urlunparse((url.scheme, url.netloc, url.path or "/", "", "", ""))


def start_native_web(workspace, host):
    executable = APP / "DeepSeek Harness.exe"
    if not executable.is_file():
        raise RuntimeError("Install DeepSeek Harness Desktop, or supply an existing clean --dsh-web-url.")
    process = subprocess.Popen(
        [str(executable), "--expose-internals", str(CLI), "--profile", "web",
         "--host", host, "--port", "0", "--no-open"],
        cwd=workspace, env=dict(os.environ, ELECTRON_RUN_AS_NODE="1"),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        encoding="utf-8", errors="replace",
    )
    announced = threading.Event()
    urls = {}

    def collect_startup():
        for line in process.stdout:
            clean_line = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", line).strip()
            if not clean_line.startswith("dsh web: http"):
                continue
            login_url = clean_line.removeprefix("dsh web: ")
            try:
                parsed = urlparse(login_url)
                if parsed.hostname != host or not parsed.port:
                    continue
                clean_url = native_web_url(urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", "", "")))
            except ValueError:
                continue
            urls.update(clean=clean_url, login=login_url)
            announced.set()

    threading.Thread(target=collect_startup, daemon=True).start()
    deadline = time.monotonic() + 45
    try:
        while process.poll() is None and time.monotonic() < deadline:
            if announced.wait(timeout=0.25):
                return process, urls["clean"], urls["login"]
        raise RuntimeError("The official DSH Web host did not announce its login URL. "
                           "Check the installed DSH Web profile or supply --dsh-web-url.")
    except BaseException:
        stop_tunnel(process)
        raise


def main():
    global TOKEN, COOKIE_TOKEN, PUBLIC_ORIGIN, PROJECT_DIR, PROJECTS, INCLUDE_MANAGED, DSH_WEB_URL, DSH_WEB_PROCESS
    parser = argparse.ArgumentParser(description="手机浏览器用的 Codex 本机网页桥接器")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--quick-tunnel", action="store_true", help="Start a temporary Cloudflare HTTPS tunnel")
    modes.add_argument("--lan", action="store_true", help="允许同一局域网设备访问；仅在可信网络使用")
    modes.add_argument("--public-url", help="Cloudflare Access protected HTTPS origin")
    parser.add_argument("--workspace", type=Path, required=True, help="Default TwinRelay project directory")
    parser.add_argument("--project", type=Path, action="append", default=[],
                        help="Additional directory allowed in the Pocket project picker; repeat as needed")
    parser.add_argument("--cloudflared", help="Path to cloudflared.exe")
    parser.add_argument("--include-managed", action="store_true",
                        help="Also show conversation workspaces created by TwinRelay")
    native = parser.add_mutually_exclusive_group()
    native.add_argument("--dsh-web", action="store_true", help="Start the installed native DSH Web frontend")
    native.add_argument("--dsh-web-url", help="Link an existing DSH Web root (omit its login token)")
    parser.add_argument("--dsh-web-host", help="Concrete private LAN IPv4 address for --dsh-web with --lan")
    parser.add_argument("--port", default=8765, type=int)
    args = parser.parse_args()
    if args.public_url:
        url = urlparse(args.public_url)
        if args.lan or url.scheme != "https" or not url.hostname or url.username or url.path not in ("", "/") or url.query or url.fragment:
            parser.error("--public-url requires an HTTPS origin and cannot be combined with --lan")
        PUBLIC_ORIGIN = f"https://{url.netloc}"
    native_host = "127.0.0.1"
    if args.dsh_web_host and not (args.dsh_web and args.lan):
        parser.error("--dsh-web-host requires --dsh-web and --lan")
    if args.dsh_web and (args.quick_tunnel or args.public_url):
        parser.error("Use --dsh-web-url with a separately protected HTTPS native endpoint in public Pocket mode.")
    if args.dsh_web and args.lan:
        try:
            native_host = str(ipaddress.IPv4Address(args.dsh_web_host))
            if ipaddress.ip_address(native_host).is_loopback:
                raise ValueError
            native_web_url(f"http://{native_host}/")
        except (ipaddress.AddressValueError, ValueError):
            parser.error("--dsh-web with --lan requires --dsh-web-host with this computer's private LAN IPv4 address.")
    if args.dsh_web_url:
        try:
            DSH_WEB_URL = native_web_url(args.dsh_web_url, public_pocket=bool(args.quick_tunnel or args.public_url))
        except ValueError as error:
            parser.error(str(error))
    try:
        PROJECTS = configure_projects(args.workspace, args.project)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    PROJECT_DIR = next(iter(PROJECTS.values()))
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
    try:
        if args.dsh_web:
            try:
                DSH_WEB_PROCESS, DSH_WEB_URL, native_login = start_native_web(PROJECT_DIR, native_host)
            except (OSError, RuntimeError) as error:
                parser.error(str(error))
            print("DSH Web login URL (private, for your own device): " + native_login, flush=True)
        print("Codex 手机网页桥接器已启动")
        print("项目目录：" + str(PROJECT_DIR))
        print("访问口令：" + TOKEN)
        print("访问地址：" + (PUBLIC_ORIGIN or f"http://127.0.0.1:{port}"), flush=True)
        if args.lan:
            try:
                ip = native_host if args.dsh_web else socket.gethostbyname(socket.gethostname())
                print(f"手机打开：http://{ip}:{port}", flush=True)
            except OSError:
                print(f"手机打开：http://电脑局域网IP:{port}", flush=True)
            print("按 Ctrl+C 停止服务。不要将端口转发到公网。")
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if DSH_WEB_PROCESS is not None:
            stop_tunnel(DSH_WEB_PROCESS)
        if tunnel is not None:
            stop_tunnel(tunnel)


if __name__ == "__main__":
    main()
