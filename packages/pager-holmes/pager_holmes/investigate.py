"""One investigation, from an alert to a list of suspects, by HolmesGPT itself.

    python -m pager_holmes.investigate WHERE.json ALERT.txt OUT_DIR --model openai/... [--api-base URL]

WHERE.json is what `pager_replay.play` prints: addresses of the stores, the cluster's key, and `now`. HolmesGPT's own loop, prompt and tools run untouched;
ours are the gate every answer passes (wrap.py), the clock, the limits, and a second question, without tools, that asks for the answer as a list.
"""
from __future__ import annotations
import argparse
import json
import os
import time
from datetime import datetime, UTC
from pathlib import Path

# HolmesGPT gives each tool 800 MB unless told otherwise, and its manual says when to raise that. Our kubectl ran into it on 2 of 12 questions and crashed. Before HolmesGPT is loaded: it reads this once.
os.environ.setdefault("TOOL_MEMORY_LIMIT_MB", "2000")

import time_machine
from holmes.core.llm import DefaultLLM, LLM
from holmes.core.prompt import build_initial_ask_messages
from holmes.core.tool_calling_llm import ToolCallingLLM
from holmes.core.tools import Toolset
from holmes.plugins.toolsets import load_builtin_toolsets
from pydantic import BaseModel, Field

from .wrap import ALLOWED, Clean, Evidence, Gate, NotWrapped, as_it_is

VERSION = "0.50.0"


class Suspect(BaseModel):
    part: str = Field(description="the service or component, by the name it has in the cluster")
    what: str = Field(description="what is wrong with it, in one short sentence")
    why: str = Field(description="the evidence, in one or two sentences")


class Answer(BaseModel):
    suspects: list[Suspect] = Field(description="possible root causes, the most likely first, at most five")
    unsure: bool = Field(description="true if the evidence doesn't point to one cause")


AS_A_LIST = ("Now give your conclusion as JSON only, matching this schema. List possible root causes, the most likely first, at most five. "
             "A root cause is where the trouble began, not where it was noticed. Say unsure = true if the evidence does not point to one cause.\n\n")


def toolsets(where: dict) -> list[Toolset]:
    """The four sources, HolmesGPT's own tools, pointed at one shop. Everything else it brings stays out of the box."""
    config = {
        "prometheus/metrics": {"prometheus_url": where["prometheus"]},
        "grafana/loki": {"api_url": where["loki"]},
        "grafana/tempo": {"api_url": where["tempo"]},
        "kubernetes/core": None,
    }
    if "kubeconfig" in where:
        os.environ |= {"KUBECONFIG": where["kubeconfig"], "PAGER_NOW": str(where["now"])}
    if "kubectl" in where:
        os.environ["PATH"] = str(Path(where["kubectl"]).parent) + os.pathsep + os.environ["PATH"]
    found = {t.name: t for t in load_builtin_toolsets() if t.name in ALLOWED}
    if set(found) != set(ALLOWED):
        raise NotWrapped(f"this HolmesGPT has no {sorted(set(ALLOWED) - set(found))}: is it {VERSION}?")
    for name, tools in found.items():
        tools.enabled = True
        if config[name]:
            tools.config = config[name]
        tools.check_prerequisites(silent=True)
    return list(found.values())


class Counted(LLM):
    """Passes every call to the model on and counts it. HolmesGPT itself only limits the number of steps; when the tokens or the minutes run out, the model gets
    no more tools and has to conclude from what it has seen. If even that goes on and on, it is stopped."""

    def __init__(self, inner: LLM, most_tokens: int, most_seconds: float = float("inf")):
        self.inner, self.model, self.most, self.seconds, self.began = inner, getattr(inner, "model", "?"), most_tokens, most_seconds, time.monotonic()
        self.calls: list[dict] = []
        self.ran_out: str | None = None

    def get_context_window_size(self):
        return self.inner.get_context_window_size()

    def get_maximum_output_token(self):
        return self.inner.get_maximum_output_token()

    def count_tokens(self, messages, tools=None):
        return self.inner.count_tokens(messages, tools)

    def completion(self, *a, **k):
        used, began = sum(c["in"] + c["out"] for c in self.calls), time.monotonic()
        if used >= 1.5 * self.most or began - self.began >= 1.5 * self.seconds:
            raise RuntimeError(f"stopped: {used} tokens and {began - self.began:.0f} seconds used, {self.most} and {self.seconds} allowed")
        if k.get("tools") and (used >= self.most or began - self.began >= self.seconds):
            self.ran_out = "tokens" if used >= self.most else "time"
            k |= {"tools": None, "tool_choice": None}
        answer = self.inner.completion(*a, **k)
        u, said = getattr(answer, "usage", None), answer.choices[0]
        cached = getattr(getattr(u, "prompt_tokens_details", None), "cached_tokens", None)
        self.calls.append({"in": getattr(u, "prompt_tokens", 0) or 0, "out": getattr(u, "completion_tokens", 0) or 0, "cached": cached or 0, "seconds": round(time.monotonic() - began, 1),
                           "end": getattr(said, "finish_reason", None),
                           "asks": [{"name": t.function.name, "arguments": t.function.arguments} for t in getattr(said.message, "tool_calls", None) or []]})
        return answer


def investigate(where: dict, alert: str, out: Path, llm: LLM, steps=30, most_tokens=600_000, clean: Clean = as_it_is, most_seconds: float = float("inf")) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    evidence, model, began = Evidence(out / "evidence.jsonl"), Counted(llm, most_tokens, most_seconds), time.monotonic()
    # The clock on the wall stands at the end of the recording for everything that runs in here. The other clock, for timeouts, runs on.
    with time_machine.travel(datetime.fromtimestamp(where["now"], UTC), tick=False):
        gate = Gate(toolsets(where), evidence, clean)
        (out / "tools.json").write_text(json.dumps(gate.get_all_tools_openai_format(), indent=1), encoding="utf8")
        holmes = ToolCallingLLM(gate, max_steps=steps, llm=model, tool_results_dir=None)
        messages = build_initial_ask_messages(alert, None, gate)
        try:
            first = holmes.call(messages)
            asked = [*(first.messages or messages), {"role": "user", "content": AS_A_LIST + json.dumps(Answer.model_json_schema())}]
            said = model.completion(messages=asked, tools=None, response_format={"type": "json_object"}, temperature=0.0)
        finally:                                                     # what it cost is written down even if it never answers
            (out / "calls.json").write_text(json.dumps(model.calls, indent=1, ensure_ascii=False), encoding="utf8")
    text = said.choices[0].message.content or ""
    try:
        answer = Answer.model_validate_json(text[text.index("{"):text.rindex("}") + 1]).model_dump()
    except ValueError as e:
        answer = {"suspects": [], "unsure": True, "not understood": f"{type(e).__name__}", "said": text[:4000]}
    result = {
        "holmesgpt": VERSION, "model": model.model, "now": where["now"], "alert": alert, "answer": answer, "report": first.result,
        "tool calls": evidence.n, "model calls": len(model.calls), "tokens in": sum(c["in"] for c in model.calls), "tokens out": sum(c["out"] for c in model.calls),
        "seconds": round(time.monotonic() - began, 1), "ran out of": model.ran_out, "calls": model.calls,
    }
    (out / "result.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf8")
    (out / "messages.json").write_text(json.dumps(first.messages, indent=1, ensure_ascii=False, default=str), encoding="utf8")
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("where", type=Path); p.add_argument("alert", type=Path); p.add_argument("out", type=Path)
    p.add_argument("--model", required=True); p.add_argument("--api-base"); p.add_argument("--steps", type=int, default=30); p.add_argument("--tokens", type=int, default=600_000)
    p.add_argument("--minutes", type=float, default=float("inf"))
    a = p.parse_args()
    r = investigate(json.loads(a.where.read_text()), a.alert.read_text(encoding="utf8").strip(), a.out, DefaultLLM(a.model, os.environ.get("PAGER_MODEL_KEY"), a.api_base), a.steps, a.tokens, most_seconds=60 * a.minutes)
    print(json.dumps({k: v for k, v in r.items() if k != "calls"}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
