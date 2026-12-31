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
LOG = {"slowness", "traffic", "memory"}
LIMIT = 4.0        # "beyond its normal": this many spreads away
HOLD = 2           # for this many minutes in a row (a restart needs only one)
SIZE_SPAN = 3.0    # sizes this many doublings apart count as entirely different
TIME_SPAN = 5.0    # onsets this many minutes apart count as entirely different


@dataclass(frozen=True)
class Cell:
    direction: int   # +1 or -1
    size: float      # log2(1 + spreads away) at the peak
    onset: int       # minutes after the trouble began, 0 = the first


def _scale(signal, x):
    return log2(max(x, 1e-6)) if signal in LOG else x


def cell(signal: str, calm: list, trouble: list) -> Cell | None:
    """One service, one signal, one value a minute (None = no data that minute). None if it never left its normal."""
    known = [_scale(signal, x) for x in calm if x is not None]
    if len(known) < 3:
        return None
    mid = median(known)
    spread = max(1.4826 * median(abs(x - mid) for x in known), FLOOR[signal])
    z = [None if x is None else (_scale(signal, x) - mid) / spread for x in trouble]
    hold = 1 if signal == "restarts" else HOLD
    for start in range(len(z) - hold + 1):
        part = z[start:start + hold]
        if any(v is None for v in part):
            continue
        for sign in (1, -1):
            if all(v * sign >= LIMIT for v in part):
                peak = max(v * sign for v in z[start:] if v is not None)
                return Cell(sign, log2(1 + peak), start)
    return None


def pattern(series: dict) -> dict:
    """series[service][signal] = {"calm": [...], "trouble": [...]} -> {(service, signal): Cell} for whatever moved."""
    out = {}
    for service, signals in series.items():
        for signal, part in signals.items():
            if signal in SIGNALS and (c := cell(signal, part["calm"], part["trouble"])):
                out[(service, signal)] = c
    return out


def cell_gap(a: Cell | None, b: Cell | None) -> float:
    """0 = the same, 1 = nothing in common."""
    if a is None or b is None or a.direction != b.direction:
        return 1.0
    return 0.5 * min(1, abs(a.size - b.size) / SIZE_SPAN) + 0.5 * min(1, abs(a.onset - b.onset) / TIME_SPAN)


def first_moves(p: dict) -> dict:
    out = {}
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
    """How differently two copies failed: 0 = the same, 2 = as different as can be."""
    moved = a.keys() | b.keys()
    if not moved:
        return 0.0
    return sum(cell_gap(a.get(k), b.get(k)) for k in moved) / len(moved) + swapped(a, b)


def readable(p: dict) -> list:
    return [{"service": s, "signal": g, **asdict(c)} for (s, g), c in sorted(p.items(), key=lambda kv: (kv[1].onset, kv[0]))]
