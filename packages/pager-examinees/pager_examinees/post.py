"""Letters between two machines that can't reach each other: the comments of one issue in a private repository.

Each letter is a comment: `KIND ID PART/PARTS` and, below it, packed JSON. Nothing listens on the internet, and only the repository's own accounts can write.
Standard library only.
"""
from __future__ import annotations
import base64
import gzip
import json
import time
import urllib.error
import urllib.request

API, MOST = "https://api.github.com", 60_000          # a comment holds 65,536 characters


def pack(kind: str, name: str, what) -> list[str]:
    body = base64.b64encode(gzip.compress(json.dumps(what, ensure_ascii=False, default=str).encode())).decode()
    parts = [body[i:i + MOST] for i in range(0, len(body), MOST)]
    return [f"{kind} {name} {i}/{len(parts)}\n{p}" for i, p in enumerate(parts, 1)]


def unpack(parts: list[str]):
    return json.loads(gzip.decompress(base64.b64decode("".join(parts))))


class Post:
    def __init__(self, repository: str, issue: int, token: str, senders: tuple[str, ...]):
        self.url, self.token, self.senders = f"{API}/repos/{repository}/issues/{issue}/comments", token, senders
        self.last, self.since, self.tag = 0, None, None
        self.half: dict = {}

    def _ask(self, url: str, body: dict | None = None, tag: str | None = None):
        head = {"Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json", "User-Agent": "pager-examinees"}
        if tag:
            head["If-None-Match"] = tag                 # an unchanged answer costs nothing of the hourly allowance
        return urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode() if body else None, head), timeout=60)

    def send(self, kind: str, name: str, what) -> None:
        for text in pack(kind, name, what):
            for wait in (2, 5, 15, 0):
                try:
                    self._ask(self.url, {"body": text}).close()
                    break
                except (urllib.error.URLError, TimeoutError):
                    if not wait:
                        raise
                    time.sleep(wait)

    def fetch(self) -> list[tuple[str, str, dict]]:
        """The letters that came since the last time, whole ones only, in order."""
        url = f"{self.url}?per_page=100" + (f"&since={self.since}" if self.since else "")
        try:
            with self._ask(url, tag=self.tag) as r:
                self.tag, found = r.headers.get("ETag"), json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (304, 502, 503, 504):
                return []
            raise
        except (urllib.error.URLError, TimeoutError):
            return []
        out = []
        for c in found:
            if c["id"] <= self.last:
                continue
            self.last, self.since, self.tag = c["id"], c["created_at"], None
            if c["user"]["login"] in self.senders and (letter := self.read(c["body"])):
                out.append(letter)
        return out

    def read(self, text: str) -> tuple[str, str, dict] | None:
        head, _, body = text.partition("\n")
        try:
            kind, name, count = head.split()
            i, n = map(int, count.split("/"))
        except ValueError:
            return None                                  # somebody wrote a normal comment
        parts = self.half.setdefault((kind, name), {})
        parts[i] = body.strip()
        if len(parts) < n:
            return None
        del self.half[(kind, name)]
        return kind, name, unpack([parts[k] for k in range(1, n + 1)])
