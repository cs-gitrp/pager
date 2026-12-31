"""What time is it? The one thing a played-back store gets wrong.

A question without a time means "now", and for the store that is today, long after the recording ended. This front stands before Prometheus, Loki and
Tempo, puts the end of the recording where a time is missing or lies after it, and passes everything else on untouched. It only reads: whatever would
write is refused.
"""
from __future__ import annotations
import datetime
import threading
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOUR = 3600
NANO = 10**9
SAFE_POSTS = ("/api/v1/query", "/api/v1/query_range", "/api/v1/query_exemplars", "/api/v1/series", "/api/v1/labels", "/api/v1/format_query",
              "/loki/api/v1/query", "/loki/api/v1/query_range", "/loki/api/v1/series", "/loki/api/v1/labels")


def with_now(path: str, asked: dict, now: int) -> dict:
    """The times this question leaves out, as the stores themselves would fill them in."""
    q = dict(asked)
    if path.startswith("/loki/api/"):
        if path.endswith("/query"):
            q.setdefault("time", [str(now * NANO)])
        elif "since" not in q:
            q.setdefault("end", [str(now * NANO)])
            q.setdefault("start", [str((now - (HOUR if path.endswith("query_range") else 6 * HOUR)) * NANO)])
        else:
            q.setdefault("end", [str(now * NANO)])
    elif path.startswith("/api/v1/"):
        if path.endswith("/query"):
            q.setdefault("time", [str(now)])
    elif path.startswith(("/api/search", "/api/v2/search", "/api/metrics")):        # Tempo
        if "since" in q:
            return q
        q.setdefault("end", [str(now)])
        q.setdefault("start", [str(now - HOUR)])
    return q


def seconds(said: str) -> float | None:
    """A moment as the three stores take it: seconds, nanoseconds (Loki) or written out."""
    try:
        t = float(said)
        return t / NANO if t > 1e14 else t
    except ValueError:
        try:
            return datetime.datetime.fromisoformat(said.replace("Z", "+00:00")).timestamp()
        except ValueError:
            return None


def not_later(asked: dict, now: int) -> dict:
    """Nobody looks past the end. The recording went on a little while it was being packed, and that is the future."""
    q = dict(asked)
    for key in ("time", "end", "start"):
        if key in q and (t := seconds(q[key][0])) is not None and t > now:
            q[key] = [str(now * NANO) if q[key][0].isdigit() and int(q[key][0]) > 1e14 else str(now)]
    return q


def front(store: str, now: int, port: int = 0) -> tuple[str, ThreadingHTTPServer]:
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *_):
            pass

        def answer(self, code, body, kind="application/json"):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def pass_on(self, asked):
            path = urllib.parse.urlsplit(self.path).path
            url = f"{store}{path}?{urllib.parse.urlencode(not_later(with_now(path, asked, now), now), doseq=True)}"
            headers = {k: self.headers[k] for k in ("Accept",) if self.headers.get(k)}
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as r:
                    self.answer(r.status, r.read(), r.headers.get("Content-Type", "application/json"))
            except urllib.error.HTTPError as e:
                self.answer(e.code, e.read(), e.headers.get("Content-Type", "text/plain"))
            except OSError as e:
                self.answer(502, f"the recording doesn't answer: {e}".encode(), "text/plain")

        def do_GET(self):
            self.pass_on(urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query, keep_blank_values=True))

        def do_POST(self):
            path = urllib.parse.urlsplit(self.path)
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
            if path.path not in SAFE_POSTS:
                return self.answer(403, b"this is a recording: it can only be read", "text/plain")
            self.pass_on(urllib.parse.parse_qs(path.query, keep_blank_values=True) | urllib.parse.parse_qs(body, keep_blank_values=True))

        def refuse(self):
            self.answer(403, b"this is a recording: it can only be read", "text/plain")

        do_PUT = do_DELETE = do_PATCH = refuse

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}", server
