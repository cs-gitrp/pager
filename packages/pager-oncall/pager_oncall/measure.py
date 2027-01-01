"""What the shop's own measurements say, the same way for the real shop and for a copy. `bench` is pager_bench.run."""
from __future__ import annotations
from math import log2
from statistics import median

from pager_proof.pattern import CUTS, FEW, FLOOR, LIMIT, _scale
from pager_proof.repeat import CUSTOMER

from .words import PARTS

STEP = 15


def raw(bench, start: float, end: float) -> dict:
    """{question: {part: {second: value}}} every 15 seconds; pods are added up to the part they belong to."""
    out: dict = {}
    for name, (by, query) in bench.QUERIES.items():
        for who, values in bench.series(query, start, end, STEP, by).items():
            part = bench.owner(who) if by in ("k8s_pod_name", "pod") else who
            if part not in PARTS:
                continue
            into = out.setdefault(name, {}).setdefault(part, {})
            for t, v in values.items():
                into[t] = v if t not in into else max(into[t], v) if name == "memory" else into[t] + v
    return out


def picture(raw: dict, start: int, end: int, calm_until: float) -> dict:
    """part -> plain numbers every 15 s and how far it is from its own normal (0 normal, 1 = 63 spreads or more). Nothing is smoothed; what is missing stays null."""
    ticks, parts = list(range(int(start), int(end) + 1, STEP)), {}
    for part in PARTS:
        calls, failed = raw.get("calls", {}).get(part, {}), raw.get("failed", {}).get(part, {})
        calm_calls = [v for t, v in calls.items() if t <= calm_until]
        cut = next((name for least, name in CUTS if calm_calls and median(calm_calls) >= least and name in raw), None)
        slow, mem = raw.get(cut, {}).get(part, {}) if cut else {}, raw.get("memory", {}).get(part, {})
        plain = {
            "traffic": [round(calls[t], 1) if t in calls else (0 if calls else None) for t in ticks],
            "errors": [round(failed.get(t, 0) / calls[t], 4) if calls.get(t, 0) >= FEW else None for t in ticks],
            "slowness": [round(slow[t], 1) if t in slow and calls.get(t, 0) >= FEW else None for t in ticks],
            "memory": [round(mem[t] / 1048576, 1) if t in mem else None for t in ticks],
        }
        hurt = [0.0] * len(ticks)
        for signal in ("traffic", "errors", "slowness"):
            for i, z in enumerate(away(signal, plain[signal], [t <= calm_until for t in ticks])):
                if z is not None and abs(z) >= LIMIT:
                    hurt[i] = max(hurt[i], min(1.0, log2(1 + abs(z)) / 6))
        parts[part] = {**plain, "slownessIs": cut, "hurt": [round(h, 3) for h in hurt]}
    return {"ticks": ticks, "parts": parts}


def away(signal: str, values: list, calm: list) -> list:
    """Each reading in spreads from the middle of the calm ones, or nothing where nothing can be said."""
    known = [_scale(signal, v) for v, c in zip(values, calm, strict=True) if c and v is not None]
    if len(known) < 5:
        return [None] * len(values)
    mid = median(known)
    spread = max(1.4826 * median(abs(k - mid) for k in known), FLOOR[signal])
    return [None if v is None else (_scale(signal, v) - mid) / spread for v in values]


def began(picture: dict, calm_until: float, hold=8) -> int | None:
    """The second in which customers began to feel it: failures or slowness at the front door, the pages or checkout, away from normal for two minutes on end.

    This is all anybody can know of a real outage, so a copy is read the same way, although there we know when we broke it."""
    ticks, found = picture["ticks"], []
    for part in CUSTOMER:
        for signal in ("errors", "slowness"):
            zs = away(signal, picture["parts"][part][signal], [t <= calm_until for t in ticks])
            for i in range(len(zs) - hold + 1):
                if ticks[i] > calm_until and all(z is not None and z >= LIMIT for z in zs[i:i + hold]):
                    found.append(ticks[i] - STEP)
                    break
    return min(found, default=None)
