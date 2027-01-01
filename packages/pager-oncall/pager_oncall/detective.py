"""The investigator on call:   python -m pager_oncall.detective WHERE.json ALERT.txt OUT_DIR --changes CHANGES.json --model openai/... --api-base URL

HolmesGPT investigates, untouched and behind our gate (pager_holmes). Then the same model is asked once more, without tools: which of our fixed experiments fits each of its suspects?
It may only choose from the list. This program holds no key that can write anywhere; what it does is told by another one (tell.py).
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
from typing import Literal

from holmes.core.llm import DefaultLLM
from pager_holmes.investigate import investigate
from pydantic import BaseModel, Field, ValidationError

from .words import CALLS, PARTS, STORES


class Experiment(BaseModel):
    kind: Literal["change", "link", "store", "limit", "down", "none"]
    part: str | None = Field(None, description="the part it is done to; for a link, the part that calls")
    to: str | None = Field(None, description="only for link: the part that is called")
    how: Literal["closed", "slow", "down"] | None = Field(None, description="link: closed or slow. store: slow or down")
    what: Literal["memory", "processor"] | None = Field(None, description="only for limit")


class Experiments(BaseModel):
    experiments: list[Experiment] = Field(description="one for each suspect, in the same order")


def menu(suspects: list[dict], changed: list[dict]) -> str:
    return f"""You investigated an outage and named these suspects:
{json.dumps(suspects, ensure_ascii=False, indent=1)}

Each suspect will now be tested: the same trouble is made in a healthy copy of the shop, to see whether the copy fails in the same way. For each suspect choose the ONE experiment that makes exactly the trouble you suspect:
- change: put the recent change of this part on the copy. Parts that were changed: {json.dumps([{'part': c['part'], 'change': c['words']} for c in changed], ensure_ascii=False)}
- link: the connection between two parts is closed or slow. Connections (caller, called): {json.dumps(CALLS)}
- store: a store is slow or down. Stores: {json.dumps(STORES)}
- limit: a part gets too little memory or processor
- down: a part doesn't run at all
- none: the suspect only says what was seen, not what could have caused it, or nothing on this list makes that trouble

Parts: {json.dumps(PARTS)}

Answer with JSON only, matching this schema, one experiment for each suspect, in the same order:
{json.dumps(Experiments.model_json_schema())}"""


def chosen(text: str, n: int) -> list[dict]:
    """Whatever the model wrote -> exactly n choices; what can't be read is "none"."""
    try:
        raw = json.loads(text[text.index("{"):text.rindex("}") + 1]).get("experiments", [])
    except (ValueError, AttributeError):
        raw = []
    out = []
    for i in range(n):
        try:
            out.append(Experiment.model_validate(raw[i]).model_dump(exclude_none=True))
        except (IndexError, ValidationError):
            out.append({"kind": "none"})
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("where", type=Path); p.add_argument("alert", type=Path); p.add_argument("out", type=Path)
    p.add_argument("--changes", type=Path, required=True); p.add_argument("--model", required=True); p.add_argument("--api-base"); p.add_argument("--steps", type=int, default=20)
    p.add_argument("--tokens", type=int, default=400_000)
    a = p.parse_args()
    llm = DefaultLLM(a.model, os.environ.get("PAGER_MODEL_KEY"), a.api_base)
    result = investigate(json.loads(a.where.read_text()), a.alert.read_text(encoding="utf8").strip(), a.out, llm, a.steps, a.tokens)
    suspects = result["answer"]["suspects"][:3]
    if suspects:
        said = llm.completion(messages=[{"role": "user", "content": menu(suspects, json.loads(a.changes.read_text(encoding="utf8")))}], tools=None, response_format={"type": "json_object"}, temperature=0.0)
        for s, e in zip(suspects, chosen(said.choices[0].message.content or "", len(suspects)), strict=False):       # a model wrote one of the two
            s["experiment"] = e
    (a.out / "answer.json").write_text(json.dumps({"suspects": suspects, "unsure": result["answer"].get("unsure", True), "report": result["report"], "seconds": result["seconds"],
                                                   "questions": result["tool calls"], "tokens": [result["tokens in"], result["tokens out"]]}, ensure_ascii=False), encoding="utf8")


if __name__ == "__main__":
    main()
