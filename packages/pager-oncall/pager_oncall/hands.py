"""Do Pager's hands work?   python -m pager_oncall.hands --out DIR '{"kind": "down", "part": "payment"}' ...

One healthy copy, and experiments one after the other: make the trouble, watch seven minutes, take it away again, watch six. For each it says whether the customers felt it and whether they got well.
For the kinds no live run has asked for yet, so that the first time isn't during an outage. It judges nothing else and never counts."""
from __future__ import annotations
import argparse
import json
import time
import traceback
from pathlib import Path

from pager_bench import run as bench
from pager_proof.fixed import outcome

from . import experiments, measure, remedies

CALM, TROUBLE, AFTER = 6, 7, 6


def felt(at: int) -> int | None:
    start, now = at - 60 * CALM, round(time.time())
    start += -start % measure.STEP
    return measure.began(measure.picture(measure.raw(bench, start, now), start, now, at), at)


def one(said: dict, usual: dict) -> dict:
    e, why = experiments.checked(said, [], usual)
    if not e:
        return {"asked": said, "went": why}
    e |= {k: said[k] for k in ("ms", "amount") if k in said}         # a strength of our own, where there is no real shop to fit it to
    bench.say("---", e["words"])
    at, went, out = round(time.time()), "done", {"asked": said, "experiment": e}
    try:
        experiments.do(bench, e)
    except Exception as x:                                       # noqa: BLE001 - the others are still worth trying
        went = "could not be made: " + str(x)[-400:]
    time.sleep(max(0, at + 60 * TROUBLE + 20 - time.time()))
    began = felt(at)
    fix, fix_at, healed = remedies.tries(e, [])[0], round(time.time()), "done"
    try:
        remedies.do(bench, fix)
    except Exception as x:                                       # noqa: BLE001
        healed = "could not be taken away: " + str(x)[-400:]
    time.sleep(max(0, fix_at + 60 * AFTER + 20 - time.time()))
    minutes = bench.minutes(at, CALM, TROUBLE + AFTER, blanks=99)
    after = outcome(minutes, round((fix_at - at) / 60))
    bench.say("made:", went, "| felt after", None if began is None else began - at, "s | taken away:", fix["words"], healed, "|", after["result"], "after", after.get("back_after"), "| left:", after.get("left"))
    return {**out, "at": at, "went": went, "felt after": None if began is None else began - at, "fix": fix, "fix at": fix_at - at, "fix went": healed, "after": after, "minutes": minutes}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("asked", nargs="+", type=json.loads); p.add_argument("--out", type=Path, default=Path("out"))
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    bench.build(7)
    bench.selling()
    time.sleep(60 * (4 + CALM))
    done: list[dict] = []
    for said in a.asked:
        try:
            done.append(one(said, {}))
        except Exception as x:                                   # noqa: BLE001
            traceback.print_exc()
            done.append({"asked": said, "went": "broke off: " + str(x)[-400:]})
        (a.out / "hands.json").write_text(json.dumps(done))


if __name__ == "__main__":
    main()
