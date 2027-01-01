"""Nothing a tool says reaches the model before our code has seen it.

HolmesGPT (Apache-2.0, https://github.com/HolmesGPT/holmesgpt) runs here as it is: a library, none of its source copied or changed. We subclass two of its
classes. `Wrapped` stands in for one tool, under the same name; `Gate` is the box of tools that hands out nothing but `Wrapped` ones.

What a wrapped tool guarantees:
  * the answer passes `clean` in every field the model can read (data, error, params, images, url, invocation), failed answers included;
  * if the tool or `clean` crashes, the model gets one fixed sentence, never the text of the crash;
  * question and answer are written down as they came in, before cleaning, for the evidence behind every claim;
  * if an answer can't be written down, it isn't given.
"""
from __future__ import annotations
import hashlib
import json
import threading
import time
from pathlib import Path
from typing import Any
from collections.abc import Callable

from holmes.core.tools import StructuredToolResult, StructuredToolResultStatus as Status, Tool, ToolInvokeContext, Toolset, ToolsetStatusEnum
from holmes.core.tools_utils.tool_executor import ToolExecutor
from pydantic import PrivateAttr

ALLOWED = ("prometheus/metrics", "grafana/loki", "grafana/tempo", "kubernetes/core")      # reading only. No bash, no internet, nothing that writes
CRASHED = "This tool failed. Its answer was not kept."


class NotWrapped(RuntimeError):
    """Something could reach the model without passing us. Never start like that."""


class Evidence:
    """Every question put to a tool and what came back, one line each, in order. Each line carries the fingerprint of the one before."""

    def __init__(self, path: Path):
        self.path, self.last, self.n, self._lock = Path(path), "", 0, threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch(exist_ok=False)                  # one file, one investigation

    def add(self, **what) -> int:
        with self._lock:
            row = {"n": self.n + 1, "before": self.last, **what}
            line = json.dumps(row, ensure_ascii=False, default=str)
            with self.path.open("a", encoding="utf8") as f:
                f.write(line + "\n")
            self.last, self.n = hashlib.sha256(line.encode()).hexdigest(), self.n + 1
            return self.n


Clean = Callable[[str, StructuredToolResult], StructuredToolResult]


def as_it_is(_tool: str, result: StructuredToolResult) -> StructuredToolResult:
    """Passes everything on. The reader behind glass (S1, plan step 40) takes this place later."""
    return result


class Wrapped(Tool):
    """One tool of HolmesGPT behind our code. Same name, same description, same parameters: the model can't tell."""
    _inner: Tool = PrivateAttr()
    _clean: Clean = PrivateAttr()
    _evidence: Evidence = PrivateAttr()

    def __init__(self, inner: Tool, name: str, clean: Clean, evidence: Evidence):
        super().__init__(name=name, description=inner.description, parameters=inner.parameters, user_description=inner.user_description, icon_url=inner.icon_url)
        self._inner, self._clean, self._evidence = inner, clean, evidence

    def get_openai_format(self):
        return self._inner.get_openai_format()

    def get_parameterized_one_liner(self, params: dict) -> str:
        return f"{self.name}({json.dumps(params, ensure_ascii=False, default=str)[:300]})"      # not the tool's own words: they may carry what it read

    def invoke(self, params: dict, context: ToolInvokeContext) -> StructuredToolResult:
        began, asked = time.monotonic(), json.loads(json.dumps(params, default=str))
        try:
            raw = self._inner.invoke(params, context)
        except Exception as e:                                       # noqa: BLE001 - whatever it is, its text stays with us
            self._evidence.add(tool=self.name, asked=asked, crashed=f"{type(e).__name__}: {e}", seconds=round(time.monotonic() - began, 3))
            return self._crashed(asked)
        if raw.status in (Status.APPROVAL_REQUIRED, Status.FRONTEND_PAUSE) or raw.oauth_tools:
            self._evidence.add(tool=self.name, asked=asked, refused=raw.status.value, seconds=round(time.monotonic() - began, 3))
            return StructuredToolResult(status=Status.ERROR, error="This tool only works with a person's approval. Nobody is asked during an investigation.", params=asked)
        n = self._evidence.add(tool=self.name, asked=asked, status=raw.status.value, data=raw.data, error=raw.error, seconds=round(time.monotonic() - began, 3))
        try:
            seen = self._clean(self.name, raw.model_copy(deep=True))
        except Exception as e:                                       # noqa: BLE001 - an answer we couldn't clean is no answer
            self._evidence.add(tool=self.name, about=n, cleaning_crashed=f"{type(e).__name__}: {e}")
            return self._crashed(asked)
        return StructuredToolResult(status=seen.status, error=seen.error, return_code=seen.return_code, data=seen.data, images=None, url=None, invocation=None, params=asked,
                                    elapsed_seconds=seen.elapsed_seconds)

    def _crashed(self, asked: dict) -> StructuredToolResult:
        return StructuredToolResult(status=Status.ERROR, error=CRASHED, params=asked)

    def _invoke(self, params: dict, context: ToolInvokeContext) -> StructuredToolResult:
        raise NotWrapped("only invoke() leads through the gate")


class Gate(ToolExecutor):
    """HolmesGPT's box of tools, except that it hands out only wrapped ones and refuses to exist otherwise."""

    def __init__(self, toolsets: list[Toolset], evidence: Evidence, clean: Clean = as_it_is, allowed=ALLOWED):
        strange = sorted({t.name for t in toolsets} - set(allowed))
        if strange:
            raise NotWrapped(f"not on the list of toolsets: {', '.join(strange)}")
        super().__init__(toolsets)
        silent = [(t.name, t.error) for t in toolsets if t.status != ToolsetStatusEnum.ENABLED]
        if silent:
            raise NotWrapped(f"these don't answer, so the investigation would be blind there: {silent}")
        self.tools_by_name = {name: Wrapped(tool, name, clean, evidence) for name, tool in self.tools_by_name.items()}          # type: ignore[has-type]
        self.check()

    def check(self) -> None:
        loose = sorted(n for n, t in self.tools_by_name.items() if type(t) is not Wrapped)
        if loose or not self.tools_by_name:
            raise NotWrapped(f"not wrapped: {', '.join(loose) or 'there are no tools at all'}")

    def get_tool_by_name(self, name: str, user_id: str | None = None) -> Tool | None:
        tool = self.tools_by_name.get(name)
        if tool is not None and type(tool) is not Wrapped:
            raise NotWrapped(f"not wrapped: {name}")
        return tool                                                  # and never a tool from somebody's sign-in

    def get_all_tools_openai_format(self, user_id: str | None = None) -> list:
        self.check()
        return self._get_base_tools()

    def clone_with_extra_tools(self, extra_tools: list[Tool]) -> Any:
        raise NotWrapped("nothing is added to a running investigation")
