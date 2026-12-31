"""Did the fix help?   python -m pager_proof.fixed RUNS_DIR OUT.json

Read where customers are: the front door, the shop pages and checkout; their failures and their slowness. The rules, written before the first run:

  healed      in the last three minutes none of these is away from its own calm level (the same rule as in REPEAT.md: 4 spreads, two minutes in a row)
  worse       not healed, and in the last three minutes something is clearly worse than in the three minutes before the fix:
              10 more failures in 100 calls, or twice as slow
  no change   anything else

  back after  whole minutes from the fix until the first minute from which they all stay at their calm level (only for healed)
  hurt        what the fix itself cost on the way: the worst minute after it, if that is clearly worse than before the fix by the same measure; None if it cost nothing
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


def outcome(minutes: dict, fix_minute: int) -> dict:
    """minutes: {part: {signal: {calm: [...], trouble: [...]}}}; fix_minute: how many minutes of trouble came before the fix."""
    lines = {}
    for part in CUSTOMER:
        for signal, series in signals(minutes.get(part, {})).items():
            if signal in ("errors", "slowness"):
                lines[part, signal] = series
    if not lines:
        return {"result": "void", "why": "nothing measured where customers are"}
    still, worse, cost, back = [], [], None, 0
    for key, series in lines.items():
        part, signal = key
        away = lambda values, signal=signal, calm=series["calm"]: cell(signal, calm, values) is not None      # noqa: E731
        before, after = series["trouble"][:fix_minute], series["trouble"][fix_minute:]
        end = after[-LAST:]
        if len(known(end)) < 2:                       # nobody could call at all: that is not health
            still.append(key); worse.append(key); continue
        if away(end):
            still.append(key)
            if clearly_worse(signal, median(known(before[-LAST:]) or [0.0]), median(known(end))):
                worse.append(key)
        was = median(known(before[-LAST:]) or [0.0])
        for i, v in enumerate(after):
            if clearly_worse(signal, was, v) and (cost is None or (v / max(was, 10.0) if signal == "slowness" else 10 * v) > cost["weight"]):
                cost = {"part": part, "signal": signal, "minute": i, "value": v, "before": was, "weight": v / max(was, 10.0) if signal == "slowness" else 10 * v}
        # From here on it stays calm, and this very minute is calm too (one bad minute alone is not "away").
        first = next((i for i in range(len(after) - 1) if not away(after[i:]) and not away([after[i]] * 2)), None)
        back = max(back, first if first is not None else len(after))
    result = "healed" if not still else "worse" if worse else "no change"
    if cost:
        cost.pop("weight")
    return {"result": result, "back_after": back if result == "healed" else None, "still": [f"{p} {s}" for p, s in still], "hurt": cost}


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
