"""Did the fix help?   python -m pager_proof.fixed RUNS_DIR OUT.json

Read where customers are: the front door, the shop pages and checkout; their failures and their slowness. The rules, written before the first run:

  healed            in the last three minutes none of these is away from its own calm level (the same rule as in REPEAT.md: 4 spreads), but for one minute at most
  worse             not healed, and in the last three minutes something is clearly worse than in the three minutes before the fix:
                    10 more failures in 100 calls, or twice as slow
  better, not well  not healed, nothing clearly worse, and something clearly better: 10 fewer failures in 100 calls, or twice as quick
  no change         anything else

  back after        whole minutes from the fix until the first minute from which they all stay at their calm level (only for healed)
  hurt              what the fix cost on the way, the gravest kind only: minutes in which nobody got through at all, else the worst minute for failures, else for slowness
  left              what is still away from calm at the end, with its level just before the fix and in calm

Changed after the first 16 runs (31 Dec 2026; docs/proof/FIXES.md says why, and results/fixes/first-rule.json holds what the first rule said): a call that fails at once is quick, so
the speed of a part of which half the calls or more were failing says nothing, and is no longer compared. "better, not well" and "left" are new.
Changed again on 1 Jan 2027, after a review: bad, good, bad used to pass for healed, because only two bad minutes in a row counted. None of the 16 runs reads differently.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path
from statistics import median

from .pattern import cell, signals
from .repeat import CUSTOMER

LAST = 3
MORE_ERRORS, SLOWER = 0.10, 2.0


def known(values):
    return [v for v in values if v is not None]


def clearly_worse(signal: str, before: float | None, now: float | None) -> bool:
    if before is None or now is None:
        return False
    return now >= before + MORE_ERRORS if signal == "errors" else now >= SLOWER * max(before, 10.0)


def clearly_better(signal: str, before: float | None, now: float | None) -> bool:
    if before is None or now is None:
        return False
    return now <= before - MORE_ERRORS if signal == "errors" else before >= 10.0 and now <= before / SLOWER


def outcome(minutes: dict, fix_minute: int) -> dict:
    """minutes: {part: {signal: {calm: [...], trouble: [...]}}}; fix_minute: how many minutes of trouble came before the fix."""
    lines = {}
    for part in CUSTOMER:
        for signal, series in signals(minutes.get(part, {})).items():
            if signal in ("errors", "slowness"):
                lines[part, signal] = series
    if not lines:
        return {"result": "void", "why": "nothing measured where customers are"}
    level = lambda key: median(known(lines[key]["trouble"][:fix_minute][-LAST:]) or [0.0]) if key in lines else 0.0
    still, worse, better, costs, left, back = [], [], [], [], [], 0
    for key, series in lines.items():
        part, signal = key
        away = lambda values, signal=signal, calm=series["calm"]: cell(signal, calm, values) is not None
        after, was = series["trouble"][fix_minute:], level(key)
        fair = signal == "errors" or level((part, "errors")) < 0.5        # failing is quick: that speed is no measure
        end = after[-LAST:]
        shut = sum(v is None for v in after)
        if shut and signal == "errors":
            costs.append((2, shut, {"part": part, "signal": "shut", "minutes": shut}))
        if len(known(end)) < 2:                       # nobody could call at all: that is not health
            still.append(key); worse.append(key); continue
        now = median(known(end))
        if away(end) or sum(away([v, v]) or (v is None and signal == "errors") for v in end) > 1:      # a minute in which nobody got through is a bad one
            still.append(key)
            left.append({"part": part, "signal": signal, "value": now, "before": was, "calm": median(known(series["calm"]))})
            if fair and clearly_worse(signal, was, now):
                worse.append(key)
        if fair and clearly_better(signal, was, now):
            better.append(key)
        for i, v in enumerate(after):
            if fair and clearly_worse(signal, was, v):
                costs.append((1 if signal == "errors" else 0, v if signal == "errors" else v / max(was, 10.0), {"part": part, "signal": signal, "minute": i, "value": v, "before": was}))
        # From here on it stays calm, and this very minute is calm too (one bad minute alone is not "away").
        first = next((i for i in range(len(after) - 1) if not away(after[i:]) and not away([after[i]] * 2)), None)
        back = max(back, first if first is not None else len(after))
    result = "healed" if not still else "worse" if worse else "better, not well" if better else "no change"
    return {"result": result, "back_after": back if result == "healed" else None, "still": [f"{p} {s}" for p, s in still],
            "hurt": max(costs, key=lambda c: c[:2])[2] if costs else None, "left": left}


def main(folder: Path) -> dict:
    out = {}
    for label in sorted(folder.rglob("label.json")):
        info = json.loads(label.read_text(encoding="utf8"))
        if "fix" not in info:
            continue
        got = json.loads((label.parent / "signals.json").read_text(encoding="utf8"))["minutes"]
        out[info["run"]] = {k: info[k] for k in ("fault", "fix", "words", "kind", "fix_took", "fix_went")} | outcome(got, round(info["fix_at"] / 60))
    return out


if __name__ == "__main__":
    result = main(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(result, indent=1), encoding="utf8")
    for name, r in result.items():
        print(f"{name:40} {r['result']:10} back after {r.get('back_after')}  hurt {r.get('hurt')}  {r['fix_went'][:60]}")
