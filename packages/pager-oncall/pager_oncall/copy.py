"""A healthy copy of the shop, on a machine of its own, that does what Pager orders:   python -m pager_oncall.copy --who copy-1

Orders come in a list and are done in that order, each once:
  break    put one suspected trouble in, wait, and hand back what was measured
  nothing  touch nothing for the same time: the copy that is left alone must stay calm
  fix      try one fix on what is broken by now, wait, and hand back what was measured
  home     not needed any more
It only measures. Whether two failures are the same, and whether a fix helped, is judged elsewhere.
"""
from __future__ import annotations
import argparse
import os
import sys
import time
import traceback
from typing import Any

from pager_bench import run as bench

from . import changes, experiments, measure, outages, remedies
from .wire import Teller, here

CALM, PATIENCE = 8, 130
BUSY = ("breaking", "broken", "left alone", "fixing", "fixed")


class Copy:
    def __init__(self, who: str):
        self.who, self.run = who, os.environ["GITHUB_RUN_ID"]
        self.wire = here(who, self.run)
        self.state: dict[str, Any] = {"phase": "opening", "started": round(time.time()), "done": {}}
        self.results: dict[str, Any] = {}
        self.last: dict[str, Any] = {}
        self.at = 0                                              # when it was broken, 0 before that
        self.start = 0.0
        self.teller = Teller(self.wire, self.snap, 150)
        self.teller.start()

    def mark(self, phase: str, **more):
        bench.say("phase:", phase)
        self.state = {**self.state, "phase": phase, "since": round(time.time()), **more}
        self.teller.now()

    def snap(self) -> dict:
        if self.at and self.state["phase"] in BUSY:              # an idle copy has nothing new to tell
            now = round(time.time())
            self.state = {**self.state, "sent": now}
            first = self.at - 60 * CALM
            first += -first % measure.STEP
            try:
                self.last = {"picture": measure.picture(measure.raw(bench, first, now), first, now, self.at)}
            except Exception as e:                               # noqa: BLE001
                print("no numbers:", str(e)[-300:], flush=True)
        return {"state": self.state, **self.last, **self.results}

    def open(self):
        bench.build(int(self.run) % 100_000 + 1 + int("".join(c for c in self.who if c.isdigit()) or 0), outages.shelf(self.run))
        bench.selling()
        self.mark("warming"); time.sleep(240)
        self.start = time.time()
        time.sleep(60 * CALM)
        self.mark("ready", versions=changes.versions(bench.sh))

    def obey(self, order: dict):
        kind, key = order["do"], order["id"]
        if kind in ("break", "nothing"):
            self.at, went = round(time.time()), "done"
            self.mark("breaking" if kind == "break" else "left alone", order=key, at=self.at)
            try:
                if kind == "break":
                    experiments.do(bench, order["experiment"])
            except Exception as e:                               # noqa: BLE001 - an experiment that can't be done is an answer too
                went = "could not be done: " + str(e)[-400:]
            self.mark("broken" if kind == "break" else "left alone")
            time.sleep(max(0, self.at + 60 * order["minutes"] + 20 - time.time()))
            if felt := self.felt():                              # some troubles creep in. Then the minutes count from there, or there is too little to compare
                time.sleep(max(0, felt + 60 * order["minutes"] + 20 - time.time()))
            self.hand_over(key, went=went, at=self.at)
        elif kind == "fix":
            fix_at, went = round(time.time()), "done"
            self.mark("fixing", order=key, fix_at=fix_at, fix=order["remedy"]["words"])
            try:
                remedies.do(bench, order["remedy"])
            except Exception as e:                               # noqa: BLE001
                went = "could not be carried out: " + str(e)[-400:]
            self.mark("fixed", took=round(time.time() - fix_at, 1))
            time.sleep(max(0, fix_at + 60 * order["minutes"] + 20 - time.time()))
            self.hand_over(key, went=went, at=self.at, fix_at=fix_at - self.at)

    def felt(self) -> int | None:
        """The second in which this copy's customers began to feel it, if they did."""
        now, start = round(time.time()), self.at - 60 * CALM
        start += -start % measure.STEP
        return measure.began(measure.picture(measure.raw(bench, start, now), start, now, self.at), self.at)

    def hand_over(self, key: str, **more):
        """The minutes, from when customers began to feel it where they did, otherwise from when we broke it. The real shop is read in the same way."""
        now = round(time.time())
        felt = None if "fix_at" in more else self.felt()
        zero = felt or self.at
        self.results = {**self.results, f"result-{key}": {**more, "felt": felt, "minutes": bench.minutes(zero, min(CALM, int(zero - self.start) // 60), (now - 15 - zero) // 60, blanks=99)}}
        self.mark("waiting", done={**self.state["done"], key: now})

    def serve(self):
        end = time.time() + 60 * PATIENCE
        while time.time() < end:
            for order in self.wire.hear("pager").get("pager", {}).get("orders", {}).get(self.who, []):
                if order["do"] == "home":
                    self.mark("home")
                    return
                if order["id"] not in self.state["done"]:
                    self.obey(order)
                    break
            else:
                time.sleep(12)
        self.mark("home")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--who", required=True)
    copy = Copy(p.parse_args().who)
    try:
        copy.open()
        copy.serve()
    except Exception as e:                                       # noqa: BLE001
        traceback.print_exc()
        copy.mark("lost", why=str(e)[-300:])
    copy.teller.finish()
    sys.exit(0)                                                  # one copy less is no reason to call the whole run failed: Pager takes another


if __name__ == "__main__":
    main()
