"""Is it the same failure? The real shop beside a copy that was broken on purpose (TRD 9.0, plan step 9, fifth version).

Two failures are as far apart as their signs are, on average, plus what step 2 adds when services broke in another order. A sign that left its normal on one side only used to count
as entirely different. But with 60 calls a minute a loss of a third lies right on the line between "moved" and "noise", and may fall on either side of it. So now its gap is the part
of the movement that the other side did not show: none of it, and the two are as different as before; all of it, and they are the same.

The marks come from the 24 runs of plan step 2, read over the lengths a live run has (docs/proof/LIVE.md, 1 Jan 2027, in force from the second live run on):
  same       a distance of 0.36 or less. All 18 pairs with the same fault are (the furthest: 0.33); of the 126 pairs with different faults none is, the hard pair left out (the nearest: 0.40)
  close      up to 0.45: not enough. Another copy is broken, and the middle of the two counts
  lead       the next best suspect must be 0.20 further away. Otherwise nobody can tell the two apart
Two troubles in one service can come as near as 0.03 to each other, because everybody around it suffers alike. So a second question is asked, of the accused part alone (1 Jan 2027, in force
from the third live run on): does it answer its callers the same way? All its calls are put side by side: how long they took, and how many failed.
  own        what differs is at most half of what changed. On the first 22 broken recordings the same trouble never goes beyond 0.16, another trouble in the same part is at 0.71 or more
The third version asked for the slowest in twenty, in four and in two instead. It failed its first prediction: where one call in four is slow, that cut falls on either side by luck.
The fourth version stopped there, and called a starved service a bad release once in nine: starved hard enough, half its calls are slow too. How calls go says that a part is slow, not why.
  waits      so the fifth also asks what the part stands waiting for: the processor, memory, the disk, as a share of the time (the kernel counts it). The same mark of a half. In ten trials a starved
             service waits 0.71 to 0.97 of the time, and during a trouble nothing else waits more than 0.02. Less than 0.05 is nothing
A part that nobody calls, or that answers as always, and that waits for nothing, can't be asked this. Then other troubles in it aren't ruled out, and the question says so.
"""
from __future__ import annotations
from math import sqrt
from statistics import fmean, median

from pager_proof.pattern import _scale, cell_gap, pattern, swapped
from pager_proof.repeat import shop_only

from .words import PARTS

SAME, CLOSE, LEAD, OWN = 0.36, 0.45, 0.20, 0.5
LEAST = 6          # minutes of trouble both must have
WAITS, STIR = ("waits_cpu", "waits_memory", "waits_io"), 0.05      # what a part can stand waiting for, as a share of the time; less than three seconds a minute is nothing
ENOUGH = 50        # calls to the accused part, before and during, on both sides. With fewer it can't be asked


def series(minutes: dict, take: int | None = None) -> dict:
    cut = {part: {signal: {"calm": v["calm"], "trouble": v["trouble"][:take]} for signal, v in signals.items()} for part, signals in minutes.items()}
    return {part: signals for part, signals in shop_only(cut).items() if part in PARTS}


def shown(signal: str, minutes: dict | None, cell) -> float | None:
    """How far this side went the same way over the same minutes, in the unit of the cell's size. Below zero: the other way. None: not recorded."""
    calm = [_scale(signal, x) for x in (minutes or {}).get("calm", []) if x is not None]
    then = [_scale(signal, x) for x in (minutes or {}).get("trouble", [])[cell.onset:] if x is not None]
    return None if len(calm) < 3 or len(then) < 2 else (median(then) - median(calm)) * cell.direction


def length(minutes: dict) -> int:
    return max((len(v["trouble"]) for signals in minutes.values() for v in signals.values()), default=0)


def pooled(signals: dict, which: str, take: int | None = None) -> tuple[dict, float]:
    """All calls of one part over those minutes together: ({up to so many ms: calls}, the share that failed)."""
    edges: dict[str, float] = {}
    for minute in signals["took"][which][:take]:
        for edge, n in (minute or {}).items():
            edges[edge] = edges.get(edge, 0.0) + n
    rows = [(c, e or 0.0) for c, e in zip(signals["traffic"][which][:take], signals["errors"][which][:take], strict=True) if c]
    return edges, sum(c * e for c, e in rows) / (sum(c for c, _ in rows) or 1)


def otherwise(a: dict, b: dict) -> float:
    """How many of 100 calls would have to take another time to make one of the other (the largest distance between the two running totals). 0 to 1."""
    x, y, far, all_a, all_b = 0.0, 0.0, 0.0, sum(a.values()), sum(b.values())
    for edge in sorted(a.keys() | b.keys(), key=float):
        x, y = x + a.get(edge, 0.0) / all_a, y + b.get(edge, 0.0) / all_b
        far = max(far, abs(x - y))
    return far


def waiting(signals: dict, what: str, take: int) -> tuple[float, int] | None:
    """(how much more of the time the part stood waiting for it than on a quiet day, the minutes that were read). None: not recorded."""
    calm, then = ([v for v in signals.get(what, {}).get(which, [])[:cut] if v is not None] for which, cut in (("calm", None), ("trouble", take)))
    return (fmean(then) - fmean(calm), len(then)) if len(calm) >= 3 and len(then) >= 3 else None


def own(real: dict, copy: dict, parts: list[str], take: int) -> list[dict]:
    """The accused part, here and there: how long all its calls took, how many failed, and what it stood waiting for. real, copy: the share of its calls, or of the time, that goes otherwise
    than on a quiet day. gap: what differs between the two, as a share of the larger of these. Nothing is held against it that chance explains, and a part that is as ever on both sides can't be asked."""
    out = []
    for part in parts:
        x, y = real.get(part, {}), copy.get(part, {})
        if any("took" not in s or "errors" not in s for s in (x, y)):
            continue
        (calm_x, quiet_x), (calm_y, quiet_y), (then_x, bad_x), (then_y, bad_y) = pooled(x, "calm"), pooled(y, "calm"), pooled(x, "trouble", take), pooled(y, "trouble", take)
        n, m = sum(then_x.values()), sum(then_y.values())
        if min(n, m, sum(calm_x.values()), sum(calm_y.values())) < ENOUGH:
            continue
        chance = 1.36 * sqrt(1 / n + 1 / m)                  # two draws from the same calls differ by more than this once in twenty times (Kolmogorov and Smirnov)
        for signal, a, b, apart in (("took", otherwise(calm_x, then_x), otherwise(calm_y, then_y), otherwise(then_x, then_y)), ("errors", abs(bad_x - quiet_x), abs(bad_y - quiet_y), abs(bad_x - bad_y))):
            if max(a, b) > chance:
                out.append({"part": part, "signal": signal, "real": round(a, 3), "copy": round(b, 3), "gap": round(min(1.0, apart / max(a, b)), 3) if apart > chance else 0.0})
    for part in parts:
        for what in WAITS:
            here, there = (waiting(m.get(part, {}), what, take) for m in (real, copy))
            if here and there and max(a := here[0], b := there[0]) > STIR:
                out.append({"part": part, "signal": what, "real": round(a, 3), "copy": round(b, 3), "gap": round(min(1.0, abs(a - b) / max(a, b)), 3) if abs(a - b) > STIR else 0.0})
    return sorted(out, key=lambda s: (-s["gap"], s["part"], s["signal"]))


def compare(real: dict, copy: dict, take: int | None = None, accused: list[str] | tuple = ()) -> dict:
    """Two windows of minutes -> how far apart, and sign by sign what moved in each. Only as many minutes of trouble as both have. accused: the parts the copy was broken at."""
    take = min(length(real), length(copy), take or 99)
    x, y = series(real, take), series(copy, take)
    a, b, signs = pattern(x), pattern(y), []
    show = lambda c: c and {"way": c.direction, "size": round(c.size, 3), "minute": c.onset}
    for part, signal in sorted(a.keys() | b.keys(), key=lambda k: (min(c.onset for c in (a.get(k), b.get(k)) if c), k)):
        p, q = a.get((part, signal)), b.get((part, signal))
        sign = {"part": part, "signal": signal, "real": show(p), "copy": show(q), "gap": cell_gap(signal, p, q)}
        if (c := p or q) and not (p and q):                   # it left its normal on one side only: how much of that did the other side show?
            there = shown(signal, (x if p is None else y).get(part, {}).get(signal), c)
            if there is not None:
                sign["gap"] = 1 - max(0.0, min(1.0, there / c.size))
                sign["faint"] = round(there, 3)
        signs.append(sign)
    far = sum(s["gap"] for s in signs) / len(signs) + swapped(a, b) if signs else 1.0
    for s in signs:
        s["gap"] = round(s["gap"], 3)
    at = own(real, copy, list(accused), take)
    return {"distance": round(far, 3), "minutes": take, "calm": not b, "held": sum(s["gap"] < 0.5 for s in signs), "of": len(signs), "signs": signs,
            "own": at, "apart": at[0]["gap"] if at else None}


def verdicts(found: dict[str, list[dict]]) -> dict:
    """{suspect: [what compare() said of each copy broken that way]} -> {"cause": suspect or None, "why", "each": {suspect: same | close | part | other | calm}, "lead"}

    part: everybody around it fails as in the real shop, but the accused part itself doesn't. The right part, another trouble. It can't be the cause, and it doesn't stand in the way of one."""
    far = {s: median(c["distance"] for c in them) for s, them in found.items() if them}
    apart = {s: median(known) if (known := [c["apart"] for c in found[s] if c.get("apart") is not None]) else 0.0 for s in far}
    each = {s: "calm" if all(c["calm"] for c in found[s]) else "other" if d > CLOSE else "part" if apart[s] > OWN else "same" if d <= SAME else "close" for s, d in far.items()}
    order = sorted((s for s in far if each[s] != "part"), key=lambda s: far[s])
    if not order or each[order[0]] != "same":
        why = "close" if order and each[order[0]] == "close" else "part" if "part" in each.values() else "none"
        return {"cause": None, "why": why, "each": each, "far": far, "lead": None}
    lead = round(far[order[1]] - far[order[0]], 3) if len(order) > 1 else None
    if lead is not None and lead < LEAD:
        return {"cause": None, "why": "two", "each": each, "far": far, "lead": lead, "two": order[:2]}
    return {"cause": order[0], "why": "", "each": each, "far": far, "lead": lead}
