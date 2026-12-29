"""Local stdio MCP bridge for DeepSeek Harness."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import shutil
from tempfile import TemporaryDirectory

APP = Path(os.environ.get("TWINRELAY_DSH_HOME") or
           Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "DeepSeek Harness")
CLI = APP / "resources/app.asar/dsh/node_modules/@deepseek-ai/dsh-desktop-host/lib/cli.js"
TOOL = {
    "name": "run_task",
    "description": "Send one read-only task to local DeepSeek Harness and return its answer.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "task": {"type": "string", "minLength": 1, "maxLength": 16000},
            "label": {"type": "string", "maxLength": 80,
                      "description": "Optional caller-side label; not sent to the target."},
            "workspace": {"type": "string", "description": "Absolute directory to inspect, when needed."},
        },
        "required": ["task"],
        "additionalProperties": False,
    },
}

REVERSE = "--to-codex" in sys.argv[1:]
BATCH_LIMIT = 3
TIMEOUT = 100
ANSWER_LIMIT = 24000
VERSION = "1.3.0"
PROTOCOLS = {"2025-03-26", "2025-06-18", "2025-11-25"}
STATUS = {
    "name": "connection_status",
    "description": "Check local installation paths without making a model request.",
    "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    "annotations": {"readOnlyHint": True, "openWorldHint": False},
}
if REVERSE:
    TOOL["description"] = "Delegate a read-only task to Codex and return its final answer."
BATCH = {
    "name": "run_batch",
    "description": "Run up to three independent read-only tasks in parallel. Results preserve input order.",
    "inputSchema": {
        "type": "object",
        "properties": {"tasks": {
            "type": "array", "minItems": 1, "maxItems": BATCH_LIMIT,
            "items": TOOL["inputSchema"],
        }},
        "required": ["tasks"],
        "additionalProperties": False,
    },
}


COMPARE = {
    "name": "compare_answers",
    "description": "Only when the user asks for both models: send the same task to Codex and DeepSeek Harness concurrently and return their independent answers.",
    "inputSchema": TOOL["inputSchema"],
}
PREVIEW = {
    "name": "preview_task",
    "description": "Preview where a task would go, its work directory and limits without contacting a model or returning the prompt.",
    "inputSchema": TOOL["inputSchema"],
    "annotations": {"readOnlyHint": True, "openWorldHint": False},
}


def result(message, error=False, structured=None):
    truncated = structured is None and len(message) > ANSWER_LIMIT
    if truncated:
        message = message[:ANSWER_LIMIT] + "\n[Output truncated by TwinRelay]"
    payload = structured if structured is not None else {"text": message, "truncated": truncated}
    return {
        "content": [{"type": "text", "text": message}],
        "structuredContent": payload,
        "isError": error,
    }


def codex_executable():
    return os.environ.get("DSH_BRIDGE_CODEX") or shutil.which("codex.exe")


def connection_status():
    target = "codex" if REVERSE else "deepseek-harness"
    codex = codex_executable()
    present = bool(codex and Path(codex).is_file()) if REVERSE else (
        (APP / "DeepSeek Harness.exe").is_file() and (APP / "resources/app.asar").is_file()
    )
    status = {
        "target": target, "executablePresent": present, "version": VERSION,
        "permissions": "read-only", "maxParallelTasks": BATCH_LIMIT,
        "taskTimeoutSeconds": TIMEOUT, "loginAndNetwork": "not checked",
    }
    return result(json.dumps(status), structured=status)

def validate_task(task, workspace, label):
    if os.environ.get("DSH_CODEX_DELEGATED") == "1":
        return "A delegated task cannot delegate back through this bridge."
    if not isinstance(task, str) or not task.strip():
        return "Provide a nonempty task."
    if len(task) > 16000:
        return "Task exceeds 16000 characters."
    if label is not None and (not isinstance(label, str) or len(label) > 80):
        return "Label must be a string of up to 80 characters."
    cwd = Path(workspace) if isinstance(workspace, str) and workspace else None
    if workspace is not None and (cwd is None or not cwd.is_absolute() or not cwd.is_dir()):
        return "Workspace must be an existing absolute directory."
    return None


def preview_task(task=None, workspace=None, label=None):
    error = validate_task(task, workspace, label)
    if error:
        return result(error, True)
    info = {
        "target": "codex" if REVERSE else "deepseek-harness",
        "workspace": workspace, "usesTemporaryWorkspace": workspace is None,
        "label": label, "characters": len(task), "permissions": "read-only",
        "timeoutSeconds": TIMEOUT, "modelRequests": 0,
    }
    return result(json.dumps(info, ensure_ascii=False), structured=info)


def compare_answers(task=None, workspace=None, label=None):
    error = validate_task(task, workspace, label)
    if error:
        return result(error, True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        codex = pool.submit(run_task, task, workspace, label, reverse=True)
        dsh = pool.submit(run_task, task, workspace, label, reverse=False)
        answers = [("codex", codex.result()), ("deepseek-harness", dsh.result())]
    payload = {"label": label, "answers": [
        {"target": target, "ok": not answer["isError"], **answer["structuredContent"]}
        for target, answer in answers
    ]}
    return result(json.dumps(payload, ensure_ascii=False),
                  all(answer["isError"] for _, answer in answers), payload)


def run_task(task=None, workspace=None, label=None, *, reverse=REVERSE):
    error = validate_task(task, workspace, label)
    if error:
        return result(error, True)
    cwd = Path(workspace) if workspace is not None else None
    if reverse:
        return run_codex(task, cwd)
    if not (APP / "DeepSeek Harness.exe").is_file():
        return result("Install DeepSeek Harness for Windows in its default location.", True)
    credentials = json.dumps((Path.home() / ".dsh/.credentials.yaml").as_posix(), ensure_ascii=False)
    try:
        with TemporaryDirectory(prefix="codex-dsh-") as temporary:
            home = Path(temporary)
            patch = home / "auth.yml"
            patch.write_text(
                f"- id: credentials\n  disabled: false\n  config:\n    path: {credentials}\n"
                "- id: authorization\n  disabled: false\n"
                "- id: deepseek-account\n  disabled: false\n"
                "- id: agent-default-model\n  config:\n    provider: deepseek-account\n"
                "    model: deepseek-flash\n",
                encoding="utf-8",
            )
            env = dict(os.environ, ELECTRON_RUN_AS_NODE="1", DSH_HOME=str(home / "profile"),
                       DSH_CODEX_DELEGATED="1")
            command = [
                str(APP / "DeepSeek Harness.exe"), "--expose-internals", str(CLI),
                "--profile", "headless", "--patch", str(patch),
                "--permission-mode", "read-only", "--approval-policy", "never", "-",
            ]
            run = subprocess.run(command, input=task, capture_output=True, encoding="utf-8",
                                 errors="replace", cwd=cwd or home, env=env, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return result(f"DSH timed out after {TIMEOUT} seconds.", True)
    except OSError:
        return result("Could not start the installed DeepSeek Harness CLI.", True)
    if run.returncode:
        matches = re.findall(r"^dsh: ([A-Z][A-Z_]+):", run.stderr, re.MULTILINE)
        code = matches[-1] if matches else "exit " + str(run.returncode)
        return result("DSH failed: " + code, True)
    return result(run.stdout.strip())

def run_codex(task, cwd):
    executable = codex_executable()
    if not executable:
        return result("Codex CLI executable was not found.", True)
    try:
        with TemporaryDirectory(prefix="dsh-codex-") as directory:
            output = Path(directory) / "answer.txt"
            command = [
                executable, "--ask-for-approval", "never", "exec",
                "--sandbox", "read-only", "--ephemeral", "--skip-git-repo-check",
                "--no-read-memories", "--no-subagents", "--web-search", "disabled",
                "-c", 'plugins."deepseek-harness@local-dsh".enabled=false',
                "--output-last-message", str(output), "-",
            ]
            run = subprocess.run(
                command, input=task, capture_output=True, encoding="utf-8",
                errors="replace", cwd=cwd or directory, timeout=TIMEOUT,
                env=dict(os.environ, DSH_CODEX_DELEGATED="1"),
            )
            if run.returncode or not output.is_file():
                return result(f"Codex CLI failed (exit {run.returncode}). Check Codex login and connectivity.", True)
            return result(output.read_text(encoding="utf-8").strip())
    except subprocess.TimeoutExpired:
        return result(f"Codex timed out after {TIMEOUT} seconds.", True)
    except OSError:
        return result("Could not launch Codex CLI or read its final response.", True)


def run_batch(tasks):
    if not isinstance(tasks, list) or not 1 <= len(tasks) <= BATCH_LIMIT:
        return result(f"Supply between 1 and {BATCH_LIMIT} tasks.", True)
    if any(not isinstance(task, dict) or set(task) - {"task", "workspace", "label"} for task in tasks):
        return result("Each item must be a task object.", True)
    with ThreadPoolExecutor(max_workers=len(tasks)) as pool:
        calls = [pool.submit(run_task, **task) for task in tasks]
        answers = [call.result() for call in calls]
    payload = [
        {"index": index, "label": tasks[index - 1].get("label"),
         "ok": not answer["isError"], **answer["structuredContent"]}
        for index, answer in enumerate(answers, start=1)
    ]
    batch = {"results": payload, "succeeded": sum(item["ok"] for item in payload)}
    return result(json.dumps(batch, ensure_ascii=False),
                  all(not item["ok"] for item in payload), batch)


def respond(request):
    method = request.get("method")
    params = request.get("params") or {}
    if method == "initialize":
        return {
            "protocolVersion": (params["protocolVersion"]
                                if params.get("protocolVersion") in PROTOCOLS else "2025-03-26"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "twinrelay", "version": VERSION},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [TOOL, BATCH, STATUS, PREVIEW, COMPARE]}
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if name in ("run_task", "preview_task", "compare_answers"):
            handler = {"run_task": run_task, "preview_task": preview_task,
                       "compare_answers": compare_answers}[name]
            return handler(arguments.get("task"), arguments.get("workspace"), arguments.get("label"))
        if params.get("name") == STATUS["name"]:
            return connection_status()
        if params.get("name") == BATCH["name"]:
            return run_batch((params.get("arguments") or {}).get("tasks"))
        return result("Unknown tool.", True)
    raise KeyError(method)

def serve():
    protocol = "2025-03-26"
    for line in sys.stdin.buffer:
        try:
            request = json.loads(line)
        except (ValueError, UnicodeError):
            print(json.dumps({"jsonrpc": "2.0", "id": None,
                              "error": {"code": -32700, "message": "Parse error"}}), flush=True)
            continue
        if not isinstance(request, dict) or "id" not in request:
            continue
        reply = {"jsonrpc": "2.0", "id": request["id"]}
        try:
            reply["result"] = respond(request)
            if request.get("method") == "initialize":
                protocol = reply["result"]["protocolVersion"]
            # Legacy clients receive the same data as JSON text in content.
            if protocol == "2025-03-26":
                reply["result"].pop("structuredContent", None)
        except KeyError:
            reply["error"] = {"code": -32601, "message": "Method not found"}
        except (TypeError, AttributeError, ValueError):
            reply["error"] = {"code": -32602, "message": "Invalid parameters"}
        print(json.dumps(reply, ensure_ascii=True), flush=True)


if __name__ == "__main__":
    serve()
