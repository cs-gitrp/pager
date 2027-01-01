"""An MCP server on this machine with the tools that `lend` offers on the other one:   python borrowed.py REPOSITORY ISSUE

The examinee starts it and sees ordinary tools. Each call travels as a letter and waits for its answer. Standard library only.
"""
from __future__ import annotations
import json
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pager_examinees.post import Post

PATIENCE = 180


def token() -> str:
    return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()


def latest_offer(post: Post) -> dict:
    offer: dict | None = None
    for kind, _, what in post.fetch():
        offer = what if kind == "TOOLS" else offer
    if not offer:
        raise SystemExit("nobody lends any tools")
    return offer


class Borrowed:
    def __init__(self, post: Post):
        self.post, self.waiting, self.lock = post, 0, threading.Condition()
        self.answers: dict[str, dict] = {}
        self.offer = latest_offer(post)
        threading.Thread(target=self.listen, daemon=True).start()

    def listen(self):
        while True:
            if self.waiting:
                for kind, name, what in self.post.fetch():
                    if kind == "ANSWER":
                        with self.lock:
                            self.answers[name] = what
                            self.lock.notify_all()
            time.sleep(1)

    def call(self, tool: str, params: dict) -> dict:
        name = uuid.uuid4().hex[:10]
        with self.lock:
            self.waiting += 1
        try:
            self.post.send("ASK", name, {"tool": tool, "params": params})
            with self.lock:
                if not self.lock.wait_for(lambda: name in self.answers, PATIENCE):
                    return {"ok": False, "text": "The tool didn't answer in time."}
                return self.answers.pop(name)
        finally:
            with self.lock:
                self.waiting -= 1


def serve(shop: Borrowed) -> None:
    out = threading.Lock()

    def say(ident, result):
        with out:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": ident, "result": result}) + "\n")
            sys.stdout.flush()

    def run(ident, p):
        try:
            got = shop.call(p["name"], p.get("arguments") or {})
        except Exception as e:                           # noqa: BLE001 - the examinee learns that it failed, not why
            got = {"ok": False, "text": f"This tool failed ({type(e).__name__})."}
        say(ident, {"content": [{"type": "text", "text": got["text"]}], "isError": not got["ok"]})

    for line in sys.stdin:
        ask = json.loads(line)
        method, ident = ask.get("method"), ask.get("id")
        if method == "initialize":
            say(ident, {"protocolVersion": ask["params"]["protocolVersion"], "capabilities": {"tools": {}}, "serverInfo": {"name": "shop", "version": "1"}})
        elif method == "tools/list":
            say(ident, {"tools": [{"name": t["name"], "description": t.get("description", ""), "inputSchema": t.get("parameters") or {"type": "object", "properties": {}},
                                   "annotations": {"readOnlyHint": True}} for t in shop.offer["tools"]]})
        elif method == "tools/call":
            threading.Thread(target=run, args=(ident, ask["params"]), daemon=True).start()
        elif ident is not None:
            say(ident, {})


if __name__ == "__main__":
    serve(Borrowed(Post(sys.argv[1], int(sys.argv[2]), token(), ("github-actions[bot]",))))
