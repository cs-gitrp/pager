"""On the machine where the recording plays: lends HolmesGPT's read-only tools, each behind our gate, to an examinee on another machine.

    python -m pager_examinees.lend WHERE.json ALERT.txt OUT_DIR REPOSITORY ISSUE          (the token is in GITHUB_TOKEN)

Every investigator gets the same tools, the same answers and the same clock, which stands at the end of the recording. What was asked and answered is kept here.
"""
from __future__ import annotations
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import time_machine
from holmes.core.llm import LLM
from holmes.core.tools import ToolInvokeContext
from pager_holmes.investigate import toolsets
from pager_holmes.wrap import Evidence, Gate

from .post import Post

LONGEST, QUIET = 75 * 60, 25 * 60        # seconds: in all, and without a question


class NoModel(LLM):
    """Some tools ask how much the model can read. Nothing else may reach a model from here."""
    model = "none"

    def __init__(self):
        pass

    def get_context_window_size(self):
        return 200_000

    def get_maximum_output_token(self):
        return 16_000

    def count_tokens(self, messages, tools=None):
        raise RuntimeError("no model here")

    def completion(self, *a, **k):
        raise RuntimeError("no model here")


def context(name: str) -> ToolInvokeContext:
    """Only the fields this version has; the rest keep their defaults."""
    given = {"tool_number": None, "user_approved": False, "llm": NoModel(), "max_token_count": 25_000, "tool_call_id": name, "tool_name": name, "session_approved_prefixes": [], "request_context": None}
    return ToolInvokeContext.model_construct(**{k: v for k, v in given.items() if k in ToolInvokeContext.model_fields})


def lend(where: dict, alert: str, out: Path, post: Post) -> None:
    clock = lambda: time_machine.travel(datetime.fromtimestamp(where["now"], timezone.utc), tick=False)          # noqa: E731
    with clock():
        gate = Gate(toolsets(where), Evidence(out / "evidence.jsonl"))
        offered = [t["function"] for t in gate.get_all_tools_openai_format()]
    post.fetch()                                         # whatever was written before today's exam
    post.send("TOOLS", "all", {"alert": alert, "tools": offered})
    print(f"{len(offered)} tools lent", flush=True)
    began = asked = time.monotonic()
    while time.monotonic() - began < LONGEST and time.monotonic() - asked < QUIET:
        for kind, name, what in post.fetch():
            if kind == "STOP":
                return
            if kind != "ASK":
                continue
            asked, tool = time.monotonic(), gate.get_tool_by_name(what["tool"])
            if tool is None:
                post.send("ANSWER", name, {"ok": False, "text": "There is no such tool."})
                continue
            with clock():
                got = tool.invoke(what["params"], context(name))
            text = got.get_stringified_data() if got.data is not None else ""
            post.send("ANSWER", name, {"ok": got.status.value != "error", "text": "\n".join(x for x in (got.error, text) if x) or "(nothing found)"})
            print(name, what["tool"], got.status.value, round(time.monotonic() - asked, 1), "s", flush=True)
        time.sleep(1.5)


if __name__ == "__main__":
    where, alert, out, repository, issue = sys.argv[1:]
    lend(json.loads(Path(where).read_text()), Path(alert).read_text(encoding="utf8").strip(), Path(out), Post(repository, int(issue), os.environ["GITHUB_TOKEN"], ("cs-gitrp",)))
