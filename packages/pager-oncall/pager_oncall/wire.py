"""How the machines of a live run tell each other what they see: one git ref for each, `refs/live/RUN/WHO`, one commit for each message.

A message is a few JSON files and always tells the whole state, so one that gets lost costs nothing. The chain of commits is the run's own diary.
Anybody can read it with git; writing takes the run's own key. GitHub advises 6 pushes a minute for a repository, so every machine speaks seldom (EVERY).
Standard library and git only.
"""
from __future__ import annotations
import base64
import json
import os
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from .hush import hush


class Wire:
    def __init__(self, run: str, who: str | None, remote: str, token: str | None = None, folder: Path | None = None):
        self.run, self.who, self.remote = str(run), who, remote
        self.last: str | None = None
        self.folder = Path(folder or tempfile.mkdtemp(prefix="pager-wire-"))
        self.env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_AUTHOR_NAME": "pager", "GIT_AUTHOR_EMAIL": "pager@localhost", "GIT_COMMITTER_NAME": "pager", "GIT_COMMITTER_EMAIL": "pager@localhost"}
        if token:       # through the environment, so that the key is never in a list of running commands
            key = base64.b64encode(f"x-access-token:{token}".encode()).decode()
            self.env |= {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": f"http.{remote}.extraheader", "GIT_CONFIG_VALUE_0": f"AUTHORIZATION: basic {key}"}
        self.seen: dict[str, tuple[str, dict]] = {}
        self.folder.mkdir(parents=True, exist_ok=True)
        if not (self.folder / "HEAD").exists():
            self.git("init", "-q", "--bare", str(self.folder))

    def git(self, *args: str, stdin: bytes | None = None, timeout=60) -> bytes:
        done = subprocess.run(["git", "-C", str(self.folder), *args], input=stdin, capture_output=True, env=self.env, timeout=timeout, check=False)
        if done.returncode:
            raise RuntimeError(f"git {args[0]}: {done.stderr.decode(errors='replace')[-600:]}")
        return done.stdout

    # ---- speaking

    def say(self, **files) -> bool:
        """files: name -> anything JSON can hold. False if it couldn't be sent; the next message says it all again."""
        rows = []
        for name, what in sorted(files.items()):
            blob = self.git("hash-object", "-w", "--stdin", stdin=json.dumps(hush(what), ensure_ascii=False, separators=(",", ":")).encode()).decode().strip()
            rows.append(f"100644 blob {blob}\t{name}.json\n")
        tree = self.git("mktree", stdin="".join(rows).encode()).decode().strip()
        commit = self.git("commit-tree", tree, *(["-p", self.last] if self.last else []), "-m", f"{self.who} {int(time.time())}").decode().strip()
        for wait in (3, 10, 0):
            try:
                self.git("push", "-q", "-f", self.remote, f"{commit}:refs/live/{self.run}/{self.who}")
                self.last = commit
                return True
            except (RuntimeError, subprocess.TimeoutExpired) as e:
                print("not sent:", str(e)[-300:], flush=True)
                time.sleep(wait)
        return False

    # ---- listening

    def heads(self) -> dict[str, str]:
        """who -> the newest message's name. One cheap question, for everybody at once."""
        out = {}
        for line in self.git("ls-remote", self.remote, f"refs/live/{self.run}/*").decode().splitlines():
            sha, ref = line.split("\t")
            out[ref.rsplit("/", 1)[1]] = sha
        return out

    def hear(self, *only: str) -> dict[str, dict]:
        """who -> {file: content}, everybody's newest message. Only what is new is fetched. If the line is down, what was heard last."""
        try:
            heads = self.heads()
            for who, sha in heads.items():
                if (only and who not in only) or self.seen.get(who, ("",))[0] == sha:
                    continue
                self.git("fetch", "-q", "--depth", "1", self.remote, sha)
                names = self.git("ls-tree", "--name-only", sha).decode().split()
                self.seen[who] = sha, {n.removesuffix(".json"): json.loads(self.git("show", f"{sha}:{n}")) for n in names}
        except (RuntimeError, subprocess.TimeoutExpired, ValueError) as e:
            print("not heard:", str(e)[-300:], flush=True)
        return {who: files for who, (_, files) in self.seen.items()}


class Teller(threading.Thread):
    """Sends what `snap()` returns when it changed: at once after `now()`, otherwise every `every` seconds."""

    def __init__(self, wire: Wire, snap, every: float):
        super().__init__(daemon=True)
        self.wire, self.snap, self.every, self._wake, self._end = wire, snap, every, threading.Event(), False

    def now(self):
        self._wake.set()

    def run(self):
        before = None
        while True:
            self._wake.wait(self.every)
            self._wake.clear()
            last = self._end
            try:
                files = self.snap()
                text = json.dumps(files, sort_keys=True)
                if text != before and self.wire.say(**files):
                    before = text
            except Exception as e:                               # noqa: BLE001 - telling must never stop the work
                print("teller:", str(e)[-400:], flush=True)
            if last:
                return

    def finish(self):
        self._end = True
        self._wake.set()
        self.join(180)


def here(who: str | None, run: str | None = None) -> Wire:
    """On a GitHub machine: this run, this repository, this job's own key. A run plays once: pressed again, its machines would hear the old plan and the old Yes, and obey them in a new shop."""
    if who and os.environ.get("GITHUB_RUN_ATTEMPT", "1") != "1":
        raise SystemExit("A run plays once. Start a new one instead.")
    return Wire(run or os.environ["GITHUB_RUN_ID"], who, f"https://github.com/{os.environ['GITHUB_REPOSITORY']}", os.environ.get("GH_TOKEN"))
