"""Whole nights, played minute by minute: copies that come late, never come, die, hang, can't be broken or weren't like the shop, and an investigator that is wrong, late or gone.

Whatever happens, Pager comes to an end by itself, and if it asks, it asks about what really broke the shop and for a fix that really helps. The first version of this was written by a reviewer
(1 Jan 2027) and found a hang in every ninth night. NIGHTS=500 plays more of them."""
import json
import os
import random
import unittest
from collections import Counter

from pager_oncall import experiments, plan
from test_oncall import BAD_RELEASE, NOT_QUOTE, SHOP, minutes

ROUND, LATE, RECORDED = 15, 1, 300                # seconds between two looks; rounds a message takes; when the shop's recording is there
IDEAS = [("payment", {"kind": "limit", "part": "payment", "what": "memory"}), ("checkout", {"kind": "link", "part": "checkout", "to": "payment", "how": "slow"}), ("cart", {"kind": "down", "part": "cart"}),
         ("payment", {"kind": "change", "part": "payment"}), ("db", {"kind": "none"}), ("quote", {"kind": "down", "part": "quote"}), ("astronomy-db", {"kind": "store", "part": "astronomy-db", "how": "slow"})]
ILLS = ("never comes", "dies", "hangs", "unlike", "can't be broken")


class Copy:
    def __init__(self, rng: random.Random):
        self.start, self.ready, self.ill = rng.randint(30, 120), 60 * rng.uniform(17, 27), next((x for x in ILLS if rng.random() < .05), "")
        self.end = 60 * rng.uniform(5, 70) if self.ill == "dies" else 1e9 if self.ill != "never comes" else 0
        self.slow = rng.choice((0, 0, 0, 240))                         # seconds until customers feel it
        self.state: dict = {}
        self.results: dict = {}
        self.doing: tuple | None = None
        self.at = self.fix_at = self.sent = 0.0
        self.looks: dict = {}

    def step(self, t: float, orders: list, looks, heals):
        if t >= self.end or t < self.start:
            return
        if t < self.ready:
            self.state = {"phase": "opening", "started": self.start, "done": {}}
            return
        self.state = self.state if self.state.get("phase") not in (None, "opening") else {"phase": "ready", "started": self.start, "done": {}}
        if self.doing:
            o, end = self.doing
            if t - self.sent >= 150:
                self.sent = t
                self.state = {**self.state, "sent": t}
            if t < end or self.ill == "hangs":                          # it goes on saying that it is there
                return
            self.doing, n = None, int((t - 15 - self.at) // 60)
            if o["do"] == "fix":
                well = not self.looks or o["id"].split(":")[1] in heals
                k = round((self.fix_at - self.at) / 60)
                got = {"went": "done", "fix_at": self.fix_at - self.at, "minutes": minutes(self.looks, n, k + 1 if well else None)}
            else:
                got = {"went": "could not be done: x" if self.ill == "can't be broken" and o["do"] == "break" else "done", "minutes": minutes(self.looks, n - (self.slow // 60 if self.looks else 0))}
            if self.ill == "unlike":
                got["minutes"]["shipping"]["traffic"]["calm"] = [30] * 8
            self.results[f"result-{o['id']}"] = got
            self.state = {**self.state, "phase": "waiting", "done": {**self.state["done"], o["id"]: t}}
            return
        for o in orders:
            if o["do"] == "home":
                return
            if o["id"] not in self.state["done"]:
                if o["do"] == "fix":
                    self.fix_at = t
                else:
                    self.at, self.looks = t, looks(o["experiment"]) if o["do"] == "break" and self.ill != "can't be broken" else {}
                self.doing, self.sent = (o, t + 60 * o["minutes"] + 30 + (self.slow if self.looks and o["do"] == "break" else 0)), t
                self.state = {**self.state, "phase": "fixing" if o["do"] == "fix" else "breaking", "sent": t}
                return


def night(seed: int):
    """(the case at its end, what really broke the shop, which fixes help, minutes, what was wrong with the machines)"""
    rng = random.Random(seed)
    copies = {f"copy-{i}": Copy(rng) for i in range(1, rng.choice((11, 11, 11, 5)) + 1)}
    truth = rng.choice(["change payment"] * 3 + ["limit payment memory", "link checkout payment slow"])
    looks = lambda e: BAD_RELEASE if experiments.key(e) == truth else NOT_QUOTE if e["part"] == "quote" else {}
    heals = rng.choice((("undo",), ("undo", "memory"), ("undo", "restart")))
    answer = {"suspects": [{"part": p, "what": "x", "why": "", "experiment": e} for p, e in rng.sample(IDEAS, 3)]}
    answers = rng.choice((60 * rng.uniform(20, 90),) * 4 + (1e9,))
    case, orders, said, t = plan.Case("7", 11), {}, [], 60
    while t < 200 * 60:
        t += ROUND
        shop = {"state": {"phase": "alert", "shop": "this one"}} if t < RECORDED else {"state": {**SHOP["state"], "recorded": RECORDED}, "window": {"minutes": minutes(BAD_RELEASE, min(14, (t + 240) // 60))}}
        said.append({c: dict(sorted({"state": x.state, **x.results}.items(), key=lambda f: f[0] + ".json")) for c, x in copies.items() if x.state})
        if case.look(shop, {"state": {"phase": "answered", "answer": answer} if t >= answers else {"phase": "reading"}}, said[max(0, len(said) - 1 - LATE)], now=t):
            break
        orders = json.loads(json.dumps(case.orders))
        for c, x in copies.items():
            x.step(t, orders.get(c, []), looks, heals)
    return case, truth, heals, t / 60, Counter(x.ill for x in copies.values() if x.ill)


class Nights(unittest.TestCase):
    def test_every_night_ends_and_no_question_is_wrong(self):
        ended: Counter = Counter()
        for seed in range(int(os.environ.get("NIGHTS", "30"))):
            case, truth, heals, took, ills = night(seed)
            told = f"night {seed}, {truth}, {took:.0f} min, {dict(ills)}: {case.phase}, {case.why}"
            self.assertIn(case.phase, ("asking", "stopped"), told)
            self.assertLess(took, 139, told)
            ended[case.why or case.phase] += 1
            if case.plan:
                best = next(f for f in case.plan["fixes"] if f["id"] == case.plan["recommended"])
                self.assertEqual(case.plan["cause"]["experiment"], truth, told)
                self.assertIn(best["id"], heals, told)
                self.assertTrue(all(f["id"] in heals for f in case.plan["fixes"] if f["result"] == "helped"), told)
            else:
                self.assertNotIn(case.why, ("taking it away doesn't heal the copy", "nothing that could be done in the shop heals the copy") if truth == "change payment" else (), told)
        print(dict(ended))
        self.assertGreater(ended["asking"], sum(ended.values()) / 3)


if __name__ == "__main__":
    unittest.main()
