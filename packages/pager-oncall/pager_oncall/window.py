"""The window on a live run, for the person on call, on their own PC:   python -m pager_oncall.window --folder DIR [--port 5201]

Reads what the machines tell each other (wire.py), starts a run, and carries the answer to GitHub with the person's own login (`gh`). Answers only this PC and only its own page:
a page from elsewhere can't press Yes, because every POST needs a header that a foreign page may not send and an address that is ours.
"""
from __future__ import annotations
import argparse
import json
import re
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .outages import OUTAGES
from .wire import Wire

REPO, FLOW = "cs-gitrp/pager", "oncall.yml"


def gh(*args: str, body: dict | None = None):
    done = subprocess.run(["gh", "api", *args, *(["--input", "-"] if body is not None else [])], input=json.dumps(body) if body is not None else None, capture_output=True, text=True, encoding="utf8", timeout=40, check=False)
    if done.returncode:
        raise RuntimeError(done.stderr.strip()[-300:] or "GitHub didn't answer")
    return json.loads(done.stdout) if done.stdout.strip() else None


class Window:
    def __init__(self, folder: Path):
        self.folder, self.lock = folder, threading.Lock()
        self.wires: dict[str, dict] = {}
        self.runs_: tuple[float, list[dict]] = (0.0, [])

    def runs(self, fresh=False) -> list[dict]:
        if fresh or time.time() - self.runs_[0] > 15:
            found = gh(f"repos/{REPO}/actions/workflows/{FLOW}/runs?per_page=20")["workflow_runs"]
            named = [(r, r["display_title"].rsplit(": ", 1)[-1]) for r in found]
            self.runs_ = time.time(), [{"id": str(r["id"]), "chosen": n, "status": r["status"], "ended": r["conclusion"], "started": r["run_started_at"], "url": r["html_url"]}
                                       for r, n in named if n == "surprise" or n in OUTAGES]
        return self.runs_[1]

    def run(self, run: str, have: dict[str, str]) -> dict:
        """Everybody's newest message, without those the page already has."""
        with self.lock:
            entry = self.wires.setdefault(run, {"wire": Wire(run, None, f"https://github.com/{REPO}", folder=self.folder / run), "at": 0.0, "lock": threading.Lock()})
        with entry["lock"]:
            if time.time() - entry["at"] > 6:
                entry["wire"].hear()
                entry["at"] = time.time()
            seen = dict(entry["wire"].seen)
        return {"now": round(time.time()), "heads": {w: sha for w, (sha, _) in seen.items()}, "said": {w: f for w, (sha, f) in seen.items() if have.get(w) != sha}}

    def start(self, outage: str) -> dict:
        if outage != "surprise" and outage not in OUTAGES:
            raise ValueError("there is no such outage")
        if any(r["status"] != "completed" for r in self.runs(fresh=True)):
            raise ValueError("one is running already")
        before = {r["id"] for r in self.runs_[1]}
        gh("-X", "POST", f"repos/{REPO}/actions/workflows/{FLOW}/dispatches", body={"ref": "main", "inputs": {"outage": outage}})
        for _ in range(15):
            time.sleep(2)
            if new := [r for r in self.runs(fresh=True) if r["id"] not in before]:
                return new[0]
        raise RuntimeError("GitHub took it, but the run doesn't show yet")

    def answer(self, run: str, fix: str | None, fingerprint: str) -> dict:
        """Yes to one fix of one plan, or no. GitHub checks that this person may say so; the shop checks the rest."""
        if fix is not None and not (re.fullmatch(r"[a-z-]{2,20}", fix) and re.fullmatch(r"[0-9a-f]{16}", fingerprint)):
            raise ValueError("that isn't an answer")
        waiting = [w["environment"]["id"] for w in gh(f"repos/{REPO}/actions/runs/{run}/pending_deployments") if w["environment"]["name"] == "production"]
        if not waiting:
            raise ValueError("nothing is waiting for an answer")
        gh("-X", "POST", f"repos/{REPO}/actions/runs/{run}/pending_deployments",
           body={"environment_ids": waiting, "state": "approved" if fix else "rejected", "comment": f"yes {fix} {fingerprint}" if fix else "no"})
        return {"said": "yes" if fix else "no"}


def handler(window: Window, ours: set[str]):
    class Page(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def tell(self, code: int, what):
            body = json.dumps(what, ensure_ascii=False, separators=(",", ":")).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def serve(self, do):
            if self.headers.get("Host") not in ours:
                return self.tell(403, {"why": "not from here"})
            try:
                self.tell(200, do())
            except (ValueError, KeyError, TypeError) as e:
                self.tell(400, {"why": str(e)})
            except (RuntimeError, subprocess.TimeoutExpired) as e:
                self.tell(502, {"why": str(e)[-300:]})

        def do_GET(self):
            path, _, query = self.path.partition("?")
            if path == "/live/runs":
                return self.serve(lambda: {"runs": window.runs(), "outages": OUTAGES})
            if m := re.fullmatch(r"/live/run/(\d{1,20})", path):
                have = dict(p.split(":") for p in query.removeprefix("have=").split(",") if ":" in p)
                return self.serve(lambda: window.run(m[1], have))
            self.tell(404, {"why": "nothing here"})

        def do_POST(self):
            said = self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 4096))       # read before refusing, or the line breaks under the answer
            origin = (self.headers.get("Origin") or "").removeprefix("http://")
            if self.headers.get("X-Pager") != "1" or origin not in ours:
                return self.tell(403, {"why": "not from here"})
            if self.path == "/live/start":
                return self.serve(lambda: window.start(json.loads(said)["outage"]))
            if m := re.fullmatch(r"/live/run/(\d{1,20})/answer", self.path):
                return self.serve(lambda: (lambda a: window.answer(m[1], a.get("yes") or None, a.get("fingerprint", "")))(json.loads(said)))
            self.tell(404, {"why": "nothing here"})
    return Page


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--folder", type=Path, required=True); p.add_argument("--port", type=int, default=5201); p.add_argument("--page", default="127.0.0.1:5200")
    a = p.parse_args()
    ours = {a.page, f"127.0.0.1:{a.port}", a.page.replace("127.0.0.1", "localhost")}
    print(f"http://127.0.0.1:{a.port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", a.port), handler(Window(a.folder), ours)).serve_forever()


if __name__ == "__main__":
    main()
