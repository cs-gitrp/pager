"""Does the recording answer like the live shop did?   python -m pager_replay.same LIVE_DIR ANSWERS.json.gz OUT.json

The rules, written before the counted run (docs/proof/PLAYBACK.md):

  counted      a question counts if the live shop answered it, and gave the same answer again half a minute later. If it didn't, no recording can be right.
               The first 500 that count, in the fixed order below, make the score. Many honest answers are "nothing": the mark must also hold without those.
  same         numbers: the same series at the same moments, each number within 1%
               logs: the same lines with the same labels at the same moments. If the answer was cut off at the limit, the last moment may be cut elsewhere
               traces: the same traces, and inside a trace the same spans
               the cluster: the same words. An age ("5m12s ago") may differ by the time that passed between the question and the end of the recording
               lists: the same entries
"""
from __future__ import annotations
import gzip
import json
import math
import random
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

COUNT, MARK, CLOSE = 500, 0.95, 0.01


def near(a, b) -> bool:
    a, b = float(a), float(b)
    if math.isnan(a) or math.isnan(b):
        return math.isnan(a) and math.isnan(b)
    return a == b or abs(a - b) <= CLOSE * max(abs(a), abs(b))


def key(labels: dict) -> str:
    return json.dumps(labels, sort_keys=True)


def numbers(a: list, b: list) -> str | None:
    """vector or matrix: None if the same, else why not."""
    A, B = {key(s["metric"]): s for s in a}, {key(s["metric"]): s for s in b}
    if A.keys() != B.keys():
        return f"series: {len(A.keys() - B.keys())} only live, {len(B.keys() - A.keys())} only recorded, {len(A.keys() & B.keys())} in both"
    for k in A:
        x, y = (s.get("values") or ([s["value"]] if "value" in s else s.get("histograms") or [s["histogram"]]) for s in (A[k], B[k]))
        if [p[0] for p in x] != [p[0] for p in y]:
            return f"moments of {k[:120]}: {len(x)} live, {len(y)} recorded"
        for p, q in zip(x, y, strict=True):
            if p[1] != q[1] and (isinstance(p[1], dict) or not near(p[1], q[1])):
                return f"number of {k[:120]} at {p[0]}: {str(p[1])[:60]} live, {str(q[1])[:60]} recorded"
    return None


def lines(a: list, b: list, limit: int, backward=True) -> str | None:
    flat = lambda streams: Counter((v[0], v[1], key(s["stream"])) for s in streams for v in s["values"])
    A, B = flat(a), flat(b)
    if A == B:
        return None
    if sum(A.values()) == sum(B.values()) == limit:            # cut off: which of the lines of the last moment came in is chance
        end = (min if backward else max)
        edge = {end(k[0] for k in A), end(k[0] for k in B)}
        if len(edge) == 1 and {k: n for k, n in A.items() if k[0] not in edge} == {k: n for k, n in B.items() if k[0] not in edge}:
            return None
    return f"lines: {sum((A - B).values())} only live, {sum((B - A).values())} only recorded, {sum((A & B).values())} in both"


def entries(a, b) -> str | None:
    A, B = (Counter(x if isinstance(x, str) else key(x) for x in xs) for xs in (a or [], b or []))
    return None if A == B else f"entries: {sum((A - B).values())} only live, {sum((B - A).values())} only recorded, {sum((A & B).values())} in both"


def spans(trace: dict) -> list:
    out = []
    for r in trace.get("trace", trace).get("resourceSpans", trace.get("trace", trace).get("batches", [])):
        who = key(r.get("resource", {}))
        out += [{"who": who, "span": s} for scope in r.get("scopeSpans", []) for s in scope.get("spans", [])]
    return out


AGE = re.compile(r"(?<![\w.])((?:\d+[ywdhms])+)(?![\w.])")
UNIT = {"y": 31536000, "w": 604800, "d": 86400, "h": 3600, "m": 60, "s": 1}
COUNTER = re.compile(r'"?resourceVersion"?: "\d+",?')


def words(a: str, b: str, passed: float) -> str | None:
    """Two answers of kubectl. passed: seconds between the two moments they speak of."""
    tidy = lambda t: [" ".join(line.split()) for line in COUNTER.sub("", t).splitlines() if line.strip()]
    A, B = tidy(a), tidy(b)
    if len(A) != len(B):
        return f"{len(A)} lines live, {len(B)} recorded"
    for x, y in zip(A, B, strict=True):
        if x == y:
            continue
        if AGE.sub("#", x) != AGE.sub("#", y):
            return f"live: {x[:160]} | recorded: {y[:160]}"
        for p, q in zip(AGE.findall(x), AGE.findall(y), strict=True):
            parts = [[(int(n), u) for n, u in re.findall(r"(\d+)([ywdhms])", t)] for t in (p, q)]
            seconds = [sum(n * UNIT[u] for n, u in t) for t in parts]
            if abs(seconds[0] - seconds[1]) > abs(passed) + max(UNIT[t[-1][1]] for t in parts):
                return f"age: {p} live, {q} recorded: {x[:120]}"
    return None


def same(q: dict, a: dict, b: dict, passed: float = 0.0) -> str | None:
    """None if the two answers are the same, else a few words on what differs."""
    if a["ok"] != b["ok"]:
        return f"one of them refused: {(b if a['ok'] else a)['text'][:200]}"
    if q["store"] == "kubernetes":
        return words(a["text"], b["text"], passed)
    if not a["ok"]:
        return None
    x, y = json.loads(a["text"]), json.loads(b["text"])
    if q["store"] == "tempo":
        if q["path"] == "/api/search":
            seen = lambda t: [{k: r.get(k) for k in ("traceID", "rootServiceName", "rootTraceName", "startTimeUnixNano", "durationMs")} for r in t.get("traces") or []]
            return entries(seen(x), seen(y))
        if "/traces/" in q["path"]:
            return entries(spans(x), spans(y))
        flat = lambda t: t["tagValues"] if "tagValues" in t else [f'{s["name"]}.{tag}' for s in t.get("scopes", []) for tag in s.get("tags") or []]
        return entries(flat(x), flat(y))
    x, y = x["data"], y["data"]
    if isinstance(x, dict) and "resultType" in x:
        if x["resultType"] != y["resultType"]:
            return "another kind of answer"
        if x["resultType"] == "streams":
            return lines(x["result"], y["result"], int(q["params"].get("limit", 100)))
        if x["resultType"] in ("scalar", "string"):
            return None if near(x["result"][1], y["result"][1]) else "another number"
        return numbers(x["result"], y["result"])
    return entries(x, y)


def empty(q: dict, a: dict) -> bool:
    if q["store"] == "kubernetes":
        return not a["text"].strip()
    d = json.loads(a["text"])
    d = d.get("data", d)
    return not (d.get("result") or d.get("traces") or d.get("tagValues") or d.get("scopes") or d.get("trace") or d.get("batches") or d.get("resourceSpans") if isinstance(d, dict) else d)


def judge(asked: dict, one: list, two: list, back: list) -> dict:
    """one, two: the live answers, asked twice; back: what the recording said."""
    now, order = asked["now"], list(range(len(asked["questions"])))
    random.Random(0).shuffle(order)
    out: dict[str, Any] = {"counted": 0, "same": 0, "stores": {}, "misses": [], "live itself unsure": [], "refused live": []}
    for i in order:
        q, a, b, c = asked["questions"][i], one[i], two[i], back[i]
        assert q["id"] == a["id"] == b["id"] == c["id"]
        row = out["stores"].setdefault(q["store"], {"counted": 0, "same": 0, "empty": 0, "unsure": 0})
        what = {"id": q["id"], "asked": q.get("args") or [q["path"], q["params"]]}
        if not b["ok"]:
            out["refused live"].append(what | {"why": b["text"][:200]}); continue
        unsure = same(q, a, b, b["at"] - a["at"])
        if unsure:
            row["unsure"] += 1
            out["live itself unsure"].append(what | {"why": unsure}); continue
        if out["counted"] == COUNT:
            continue
        differs = same(q, b, c, b["at"] - now)
        out["counted"] += 1; row["counted"] += 1; row["empty"] += empty(q, b)
        if differs:
            out["misses"].append(what | {"why": differs, "empty": empty(q, b)})
        else:
            out["same"] += 1; row["same"] += 1
    full = out["counted"] - sum(r["empty"] for r in out["stores"].values())
    out["score"] = round(out["same"] / max(1, out["counted"]), 4)
    missed_full = sum(not m["empty"] for m in out["misses"])
    out["with something in it"] = {"counted": full, "same": full - missed_full, "score": round(1 - missed_full / max(1, full), 4)}
    out["passed"] = out["counted"] == COUNT and out["same"] >= MARK * COUNT and full - missed_full >= MARK * full
    return out


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    read = lambda p: json.load(gzip.open(p, "rt", encoding="utf8"))
    verdict = judge(json.loads((folder / "questions.json").read_text()), read(folder / "live-1.json.gz"), read(folder / "live-2.json.gz"), read(sys.argv[2]))
    Path(sys.argv[3]).write_text(json.dumps(verdict, indent=1))
    print(f"{verdict['same']} of {verdict['counted']} the same ({verdict['score']:.1%}); with something in it: {verdict['with something in it']}; passed: {verdict['passed']}")
    for store, r in verdict["stores"].items():
        print(f"  {store:11}", r)
    for m in verdict["misses"][:60]:
        print("  MISS", m["id"], str(m["asked"])[:200], "->", m["why"][:300])
    for m in verdict["live itself unsure"][:25]:
        print("  UNSURE", m["id"], str(m["asked"])[:160], "->", m["why"][:200])
    for m in verdict["refused live"][:10]:
        print("  REFUSED", m["id"], str(m["asked"])[:160], "->", m["why"][:200])
