"""Can this model use tools?   python -m pager_holmes.valid OUT_DIR [OUT_DIR ...]

Two counts, kept apart, over everything a model asked for in an investigation (calls.json, tools.json and evidence.jsonl, written by investigate.py):

  valid       the tool exists, and its arguments are JSON that fits what the tool says it takes. This is the plan's bar: 95 in 100, or the model is out.
  understood  of the questions that reached a source, those the source could read. A question with a mistake in its PromQL, LogQL, TraceQL or kubectl isn't
              understood; one that finds nothing is.

Written down on 1 January 2027, before any model was measured for plan step 5. Standard library only.
"""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

KINDS: dict[str, type | tuple[type, ...]] = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list, "object": dict, "null": type(None)}
UNREADABLE = re.compile(r"parse error|syntax error|400 Client Error|error 400|bad_data|unknown string format|unknown identifier|unknown (shorthand )?flag|unknown command|"
                        r"invalid (argument|traceql|query|label|parameter)|doesn't have a resource type|jq: error|unable to parse", re.I)


def fits(value, schema: dict) -> bool:
    for ways in ("anyOf", "oneOf"):
        if ways in schema:
            return any(fits(value, s) for s in schema[ways])
    kinds = schema.get("type")
    kinds = [kinds] if isinstance(kinds, str) else kinds or []
    if kinds:
        if isinstance(value, bool) and "boolean" not in kinds:
            return False
        if not any(isinstance(value, KINDS.get(k, object)) for k in kinds):
            return False
    if value is not None and schema.get("enum") and value not in schema["enum"]:
        return False
    if isinstance(value, list) and schema.get("items"):
        return all(fits(v, schema["items"]) for v in value)
    if isinstance(value, dict) and "properties" in schema:
        return not wrong(value, schema)
    return True


def wrong(arguments: dict, schema: dict) -> str | None:
    """What is wrong with these arguments, or nothing."""
    known = schema.get("properties", {})
    for name in schema.get("required", []):
        if name not in arguments and not fits(None, known.get(name, {"type": "string"})):
            return f"{name} is missing"
    for name, value in arguments.items():
        if name not in known:
            return f"there is no {name}"
        if not fits(value, known[name]):
            return f"{name} is of the wrong kind"
    return None


def judged(ask: dict, tools: dict) -> str | None:
    if ask["name"] not in tools:
        return "there is no such tool"
    try:
        arguments = json.loads(ask["arguments"] or "{}")
    except ValueError:
        return "not JSON"
    return wrong(arguments, tools[ask["name"]]) if isinstance(arguments, dict) else "not an object"


def count(out: Path) -> dict:
    tools = {t["function"]["name"]: t["function"].get("parameters") or {} for t in json.loads((out / "tools.json").read_text(encoding="utf8"))}
    asks = [a for c in json.loads((out / "calls.json").read_text(encoding="utf8")) for a in c["asks"]]
    bad = [{**a, "why": why} for a in asks if (why := judged(a, tools))]
    rows = [json.loads(line) for line in (out / "evidence.jsonl").read_text(encoding="utf8").splitlines()]
    reached = [r for r in rows if "status" in r]
    unread = [r for r in reached if r["status"] == "error" and UNREADABLE.search(str(r.get("error") or "") + str(r.get("data") or "")[:2000])]
    return {"asked": len(asks), "valid": len(asks) - len(bad), "reached": len(reached), "understood": len(reached) - len(unread), "bad": bad,
            "not understood": [{"tool": r["tool"], "asked": r.get("asked"), "error": str(r.get("error"))[:300]} for r in unread]}


if __name__ == "__main__":
    for folder in sys.argv[1:]:
        print(folder, json.dumps({k: v for k, v in count(Path(folder)).items() if isinstance(v, int)}))
