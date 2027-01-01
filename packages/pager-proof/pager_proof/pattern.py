"""A failure's pattern, first version (TRD 9.0). Standard library only.

A run is minutes of calm followed by minutes of trouble. For every service and signal we ask three things:
which way did it move, how far from its own normal, and in which minute.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from math import log2
from statistics import median

SIGNALS = ("errors", "slowness", "traffic", "memory", "restarts")
# The smallest spread we believe in, per signal, in its own unit: share of calls, or doublings.
FLOOR = {"errors": 0.01, "slowness": 0.15, "traffic": 0.15, "memory": 0.05, "restarts": 0.25}
# Signals read in doublings, and the level under which it is all the same to us: 10 ms, one call a minute, 1 MB.
LEAST = {"slowness": 10.0, "traffic": 1.0, "memory": 2.0 ** 20}
LIMIT = 4.0        # "beyond its normal": this many spreads away
HOLD = 2           # for this many minutes in a row (a restart needs only one)
# How far apart two sizes must be to count as entirely different: half of all calls, or three doublings (8 times).
SIZE_SPAN = {"errors": 0.5, "slowness": 3.0, "traffic": 3.0, "memory": 3.0, "restarts": 3.0}
TIME_SPAN = 5.0    # onsets this many minutes apart count as entirely different
# "The slowest 5%" of 25 calls is one call, and one call is luck. Take the highest cut that at least five calls a minute lie beyond.
CUTS = ((100, "p95"), (20, "p75"), (10, "p50"))
FEW = 5            # with fewer calls than this in a minute, errors and slowness say nothing


@dataclass(frozen=True)
class Cell:
    direction: int   # +1 or -1
    size: float      # how far from normal in a typical bad minute: share of calls for errors, doublings for the rest
    onset: int       # minutes after the trouble began, 0 = the first


def _scale(signal, x):
    if signal == "restarts":
        return log2(1 + x)
    return log2(max(x, LEAST[signal])) if signal in LEAST else x


def cell(signal: str, calm: list, trouble: list) -> Cell | None:
    """One service, one signal, one value a minute (None = no data that minute). None if it never left its normal."""
    known = [_scale(signal, x) for x in calm if x is not None]
    if len(known) < 3:
        return None
    mid = median(known)
    spread = max(1.4826 * median(abs(x - mid) for x in known), FLOOR[signal])
    away = [None if x is None else _scale(signal, x) - mid for x in trouble]
    hold = 1 if signal == "restarts" else HOLD
    signs = (1,) if signal in ("memory", "restarts") else (1, -1)     # less memory only means that a fresh pod took over
    for start in range(len(away) - hold + 1):
        part = [v for v in away[start:start + hold] if v is not None]
        if len(part) < hold:
            continue
        for sign in signs:
            if all(v * sign >= LIMIT * spread for v in part):
                bad = [v * sign for v in away[start:] if v is not None and v * sign >= LIMIT * spread]
                return Cell(sign, median(bad), start)
    return None


def signals(raw: dict) -> dict:
    """One service as it was recorded -> what we compare. Picks the slowness that rests on enough calls, by its calm traffic."""
    out = {s: raw[s] for s in ("traffic", "memory", "restarts") if s in raw}
    calls = raw.get("traffic")
    if not calls:
        return out
    enough = {part: [c is not None and c >= FEW for c in calls[part]] for part in ("calm", "trouble")}
    keep = lambda signal: {part: [x if ok else None for x, ok in zip(raw[signal][part], enough[part], strict=True)] for part in enough}
    if "errors" in raw:
        out["errors"] = keep("errors")
    known = [c for c in calls["calm"] if c is not None]
    cut = next((name for least, name in CUTS if known and median(known) >= least), None)
    if cut in raw:
        out["slowness"] = keep(cut)
    return out


def pattern(series: dict) -> dict:
    """series[service][signal] = {"calm": [...], "trouble": [...]} -> {(service, signal): Cell} for whatever moved."""
    out = {}
    for service, by_signal in series.items():
        for signal, part in by_signal.items():
            if signal in SIGNALS and (c := cell(signal, part["calm"], part["trouble"])):
                out[(service, signal)] = c
    return out


def cell_gap(signal: str, a: Cell | None, b: Cell | None) -> float:
    """0 = the same, 1 = nothing in common."""
    if a is None or b is None or a.direction != b.direction:
        return 1.0
    return 0.5 * min(1, abs(a.size - b.size) / SIZE_SPAN[signal]) + 0.5 * min(1, abs(a.onset - b.onset) / TIME_SPAN)


def first_moves(p: dict) -> dict:
    out: dict[str, int] = {}
    for (service, _), c in p.items():
        out[service] = min(c.onset, out.get(service, c.onset))
    return out


def swapped(a: dict, b: dict) -> float:
    """Of the pairs of services that broke one after the other in both, the share whose order is turned round."""
    x, y = first_moves(a), first_moves(b)
    both = sorted(x.keys() & y.keys())
    pairs = [(i, j) for n, i in enumerate(both) for j in both[n + 1:] if x[i] != x[j] and y[i] != y[j]]
    return sum((x[i] < x[j]) != (y[i] < y[j]) for i, j in pairs) / len(pairs) if pairs else 0.0


def distance(a: dict, b: dict) -> float:
    """How differently two copies failed: 0 = the same, 2 = as different as can be. Two that show nothing have nothing in common."""
    moved = a.keys() | b.keys()
    if not moved:
        return 1.0
    return sum(cell_gap(k[1], a.get(k), b.get(k)) for k in moved) / len(moved) + swapped(a, b)


def readable(p: dict) -> list:
    return [{"service": s, "signal": g, **asdict(c)} for (s, g), c in sorted(p.items(), key=lambda kv: (kv[1].onset, kv[0]))]
