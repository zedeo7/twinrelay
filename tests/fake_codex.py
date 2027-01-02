#!/usr/bin/env python3
"""Deterministic stand-in for the Codex CLI used by TwinRelay tests."""
import json
import os
from pathlib import Path
import sys
import time
import uuid


def main():
    args = sys.argv[1:]
    mode = os.environ.get("FAKE_CODEX_MODE", "success")
    output = None
    for index, value in enumerate(args):
        if value == "--output-last-message" and index + 1 < len(args):
            output = Path(args[index + 1])
    prompt = sys.stdin.read()
    if mode == "sleep":
        time.sleep(float(os.environ.get("FAKE_CODEX_SLEEP", "2")))
    if mode == "usage_limit":
        sys.stderr.write("user | " + prompt.replace("\n", " ") + " | ERROR: private prompt\n")
        sys.stderr.write("ERROR: You've hit your usage limit. Try again at 6:55 PM.\n")
        return 1
    if mode == "auth":
        sys.stderr.write("ERROR: Not logged in. Please run codex login.\n")
        return 1
    if mode == "busy":
        sys.stderr.write("ERROR: thread already has an active writer.\n")
        return 1
    if mode == "sandbox":
        sys.stderr.write("Error: Access is denied. (os error 5)\n")
        return 1
    answer = os.environ.get("FAKE_CODEX_ANSWER", "FAKE_CODEX_OK")
    if output is not None:
        output.write_text(answer, encoding="utf-8")
    if "--json" in args:
        thread_id = os.environ.get("FAKE_CODEX_THREAD_ID", str(uuid.uuid4()))
        print(json.dumps({"type": "thread.started", "thread_id": thread_id}), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
