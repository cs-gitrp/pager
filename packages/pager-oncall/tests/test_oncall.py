"""Pager's decisions, played through without a single machine."""
import http.client
import json
import subprocess
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from itertools import combinations
from pathlib import Path

from pager_oncall import changes, experiments, outages, plan, remedies, window
from pager_oncall.alike import unlike
from pager_oncall.compare import OWN, SAME, compare, verdicts
from pager_oncall.pager import message
from pager_oncall.wire import Wire

CALM = {"checkout": (70, 0.0, 28), "payment": (70, 0.0, 2), "frontend": (2400, 0.0, 30), "frontend-proxy": (1250, 0.0, 30), "quote": (70, 0.0, 2), "shipping": (140, 0.0, 5), "email": (70, 0.0, 4)}
BAD_RELEASE = {"checkout": {"errors": .33}, "payment": {"errors": .32}}
NOT_QUOTE = {"quote": {"p50": 300}, "shipping": {"p95": 400}, "checkout": {"p95": 500}}


def spread(one: dict) -> dict:
    """A minute's calls by how long they took, to go with the three cuts."""
    out: dict[str, float] = {}
    for share, cut in ((.5, "p50"), (.25, "p75"), (.25, "p95")):
        out[str(one[cut])] = out.get(str(one[cut]), 0) + share * one["traffic"]
    return out


def recorded(run_minutes: str, run_took: str) -> dict:
    """Recordings as the recorder writes them today: how long the calls took was asked of the first ones afterwards, and lies in a file of its own."""
    found, took = (json.loads((Path(__file__).parents[3] / "results" / f).read_text(encoding="utf8")) for f in (run_minutes, run_took))
    return {run: {part: {**s, **({"took": took[run][part]} if part in took[run] else {})} for part, s in parts.items()} for run, parts in found.items()}


def minutes(bad: dict, trouble=8, until=None) -> dict:
    """Eight calm minutes, then `bad`; well again from minute `until` on."""
    out = {}
    for part, (calls, errors, ms) in CALM.items():
        well = {"traffic": calls, "errors": errors, "p95": ms, "p75": ms, "p50": ms, "memory": 5e7, "restarts": 0}
        ill = well | bad.get(part, {})
        well["took"], ill["took"] = spread(well), spread(ill)
        out[part] = {s: {"calm": [well[s]] * 8, "trouble": [ill[s] if until is None or i < until else well[s] for i in range(trouble)]} for s in well}
    return out


def change(part, at=900, words="a release"):
    return {"part": part, "at": at, "revision": 2, "words": words, "patch": {"container": part, "fields": {"image": "x:1"}}}


SHOP = {"state": {"phase": "recorded", "shop": "this one", "began": 1000, "changes": [change("quote", 700), change("payment", 990), change("email", 500)], "usual": {"payment": {"memory": 8e7, "cpu": .01, "p50": [2, 2]}}},
        "window": {"minutes": minutes(BAD_RELEASE, 10)}}


class World:
    """Copies that do as they are told at once. truth: what really broke the shop; heals: the fixes that help."""

    def __init__(self, n=11, truth="change payment", heals=("undo",), answer=None, gone=()):
        self.case, self.copies, self.truth, self.heals, self.gone = plan.Case("7", n), {f"copy-{i}": {"state": {"phase": "ready", "started": 0, "done": {}}} for i in range(1, n + 1)}, truth, heals, gone
        self.detective = {"state": {"phase": "answered", "answer": {"suspects": answer or []}}}

    def looks(self, experiment):
        return BAD_RELEASE if experiments.key(experiment) == self.truth else NOT_QUOTE if experiment["part"] == "quote" else {}

    def obey(self):
        for c, orders in self.case.orders.items():
            if c not in self.copies or c in self.gone:
                continue
            files, ill = self.copies[c], {}
            for o in orders:
                if o["do"] == "home":
                    continue
                if o["do"] == "break":
                    ill = files["ill"] = self.looks(o["experiment"])
                    files[f"result-{o['id']}"] = {"went": "done", "minutes": minutes(ill, o["minutes"])}
                elif o["do"] == "nothing":
                    files[f"result-{o['id']}"] = {"went": "done", "minutes": minutes({}, o["minutes"])}
                else:
                    well = o["id"].split(":")[1] in self.heals
                    files[f"result-{o['id']}"] = {"went": "done", "fix_at": 240, "minutes": minutes(files["ill"], 12, 5 if well else None)}
                files["state"] = {**files["state"], "phase": "waiting", "done": {**files["state"]["done"], o["id"]: 1}}

    def play(self, looks=12, shop=SHOP, detective=None):
        for _ in range(looks):
            if self.case.look(shop, detective if detective is not None else self.detective, self.copies, now=100):
                break
            self.obey()
        return self.case


class Decisions(unittest.TestCase):
    def test_a_bad_release_is_proven_and_one_question_asked(self):
        case = World(answer=[{"part": "checkout", "what": "returns errors", "why": "", "experiment": {"kind": "none"}}], heals=("undo", "two")).play()
        self.assertEqual(case.phase, "asking")
        self.assertEqual(case.plan["cause"]["part"], "payment")
        self.assertEqual({s["experiment"]["part"]: s["verdict"] for s in case.suspects if s["experiment"]}, {"payment": "same", "quote": "other", "email": "calm"})
        self.assertEqual(case.plan["recommended"], "undo")
        self.assertEqual({f["id"]: f["result"] for f in case.plan["fixes"]}, {"undo": "helped", "two": "helped", "restart": "nothing", "memory": "nothing", "restart-caller": "nothing", "restart-all": "nothing", "nothing": "nothing"})
        self.assertIn("what was seen", next(s for s in case.suspects if "said" in s)["why"])
        self.assertTrue(case.control["calm"])
        self.assertEqual(plan.fingerprint(case.plan), case.plan["fingerprint"])
        json.dumps(case.told())

    def test_it_says_whether_another_trouble_in_the_same_part_was_tried(self):
        self.assertEqual(World().play().plan["cause"]["beside"], [])
        two = World(answer=[{"part": "payment", "what": "short of memory", "why": "", "experiment": {"kind": "limit", "part": "payment", "what": "memory"}}]).play()
        self.assertEqual(two.plan["cause"]["beside"], ["s4"])

    def test_what_both_name_is_tried_once(self):
        case = World(answer=[{"part": "payment", "what": "bad release", "why": "", "experiment": {"kind": "change", "part": "payment"}}]).play()
        self.assertEqual([s["by"] for s in case.suspects if s["experiment"]["part"] == "payment"], [["changed", "investigator"]])

    def test_nothing_fits_then_nothing_is_asked(self):
        case = World(truth="link checkout payment closed").play()
        self.assertEqual((case.phase, case.plan, case.why), ("stopped", None, "none of them fails like the real shop"))

    def test_the_investigator_finds_what_no_change_explains(self):
        case = World(truth="link checkout payment closed", answer=[{"part": "payment", "what": "can't be reached", "why": "", "experiment": {"kind": "link", "part": "checkout", "to": "payment", "how": "closed"}}]).play()
        self.assertEqual((case.phase, case.plan["cause"]["experiment"], case.plan["cause"]["by"]), ("asking", "link checkout payment closed", ["investigator"]))

    def test_the_cause_goes_before_a_faster_way_round(self):
        undo = {"id": "undo", "backAfter": 1, "hurt": {"signal": "slowness", "value": 900}}
        fast = {"id": "memory", "backAfter": 0, "hurt": None}
        self.assertLess(plan.cost(undo), plan.cost(fast))
        self.assertLess(plan.cost(fast), plan.cost({**undo, "hurt": {"signal": "shut", "minutes": 2}}), "but not when the shop has to shut for it")

    def test_two_that_look_the_same_are_not_told_apart(self):
        world = World(answer=[{"part": "payment", "what": "down", "why": "", "experiment": {"kind": "down", "part": "payment"}}])
        world.looks = lambda e: BAD_RELEASE if e["part"] == "payment" else {}
        case = world.play()
        self.assertEqual((case.phase, case.why), ("stopped", "two causes look the same"))

    def test_the_right_part_but_another_trouble_and_pager_finds_it_itself(self):
        """The shop's quotes are short of processor time. Only their new release is suspected, and it stops the same orders."""
        around = {"checkout": {"p95": 900, "p75": 800, "p50": 700}, "shipping": {"p95": 800, "p75": 700, "p50": 600}}
        few, all_ = around | {"quote": {"p95": 900}}, around | {"quote": {"p95": 900, "p75": 900, "p50": 900}}
        shop = {"state": {**SHOP["state"], "changes": [change("quote", 990)], "usual": {"quote": {"memory": 3e7, "cpu": .0025}}}, "window": {"minutes": minutes(few, 10)}}
        world = World(truth="limit quote processor", heals=("undo",))
        world.looks = lambda e: all_ if e["kind"] == "change" else few if e.get("what") == "processor" else {}
        case = world.play(shop=shop)
        self.assertEqual({s["words"]: s["verdict"] for s in case.suspects}, {"a release": "part", "shipping prices has too little processor": "same", "shipping prices has too little memory": "calm"})
        self.assertEqual((case.phase, case.plan["cause"]["by"], case.plan["cause"]["named"], case.plan["cause"]["beside"]), ("asking", ["pager"], False, ["s1", "s3"]))
        world = World()
        world.looks = lambda e: all_ if e["kind"] == "change" else {}
        case = world.play(shop=shop)
        self.assertEqual((case.phase, case.why, case.plan), ("stopped", "the right part, but another trouble", None))

    def test_taking_it_away_must_heal(self):
        case = World(heals=("restart",)).play()
        self.assertEqual((case.phase, case.why), ("stopped", "taking it away doesn't heal the copy"))

    def test_a_proven_change_does_not_wait_for_the_investigator(self):
        """Live run 2 had its cause and a fix that heals, and waited most of an hour for a slow model before it asked."""
        case = World().play(detective={"state": {"phase": "reading"}})
        self.assertEqual((case.phase, case.plan["heard"], case.plan["recommended"]), ("asking", False, "undo"))
        self.assertTrue(all(f["result"] for f in case.plan["fixes"]), "every fix was tried all the same")
        self.assertTrue(World().play().plan["heard"])

    def test_without_a_proven_change_it_waits_for_the_investigator(self):
        world = World(truth="link checkout payment closed")
        case = world.play(detective={"state": {"phase": "reading"}})
        self.assertEqual((case.phase, case.cause), ("breaking", None))
        self.assertGreaterEqual(len(case.free(world.copies)), 3, "there are copies left for what it may name")
        case.look(SHOP, {"state": {"phase": "failed"}}, world.copies, now=100)
        self.assertEqual((case.phase, case.why), ("stopped", "none of them fails like the real shop"))

    def test_a_change_that_holds_a_key_is_named_but_not_tried(self):
        shop = {**SHOP, "state": {**SHOP["state"], "changes": [{**change("payment"), "patch": None, "kept": ["API_KEY"]}]}}
        case = World().play(shop=shop)
        self.assertEqual([(s["words"], s["experiment"]) for s in case.suspects if "changed" in s["by"]], [("a release", None)])
        self.assertIn("API_KEY may hold a key", case.suspects[0]["why"])
        self.assertIsNone(case.cause)

    def test_a_lost_copy_is_replaced(self):
        world = World(gone=("copy-1",))
        world.play(looks=3)
        self.assertNotEqual(world.case.phase, "asking")
        world.copies["copy-1"]["state"] |= {"phase": "lost"}
        self.assertEqual(world.play().phase, "asking")

    def test_the_copy_that_proved_it_may_go_quiet_for_a_moment(self):
        """Found by the type check: the fixes are planned from that copy's own minutes, and without them Pager itself went down."""
        world = World()
        while not world.case.cause:
            world.play(looks=1)
        world.case.fixes, quiet = [], world.copies.pop(world.case.cause["copies"][0])
        self.assertFalse(world.case.look(SHOP, world.detective, world.copies, now=100))
        self.assertEqual(world.case.fixes, [])
        world.copies[world.case.cause["copies"][0]] = quiet
        self.assertEqual(world.play().phase, "asking")

    def test_two_minutes_of_trouble_are_no_evidence(self):
        """Found by the review of 1 Jan 2027: a trouble that crept in late was compared on its first two minutes, and two of them looked the same."""
        world = World()
        world.case.look(SHOP, world.detective, world.copies, now=100)
        world.obey()
        s = next(s for s in world.case.suspects if s["experiment"]["part"] == "payment")
        first = s["copies"][0]
        world.copies[first][f"result-{s['id']}-1"]["minutes"] = minutes(BAD_RELEASE, 2)
        world.case.look(SHOP, world.detective, world.copies, now=100)
        self.assertNotIn("verdict", s)
        self.assertIn(first, world.case.lost)
        self.assertNotIn(first, s["copies"])
        self.assertEqual(world.play().phase, "asking", "another copy took its place")

    def test_a_machine_that_dies_never_holds_it_up(self):
        """Each of these waited for ever: a copy that never answers its first order, copies that never start, an investigator that is gone, and the copy that proved it."""
        mute = World(gone=("copy-1",))
        mute.play(looks=3)
        self.assertNotEqual(mute.case.phase, "asking")
        mute.case.look(SHOP, mute.detective, mute.copies, now=100 + plan.SILENT + 1)
        self.assertIn("copy-1", mute.case.lost)
        few = World(n=2, truth="link checkout payment closed")
        few.case.expected = 11
        self.assertEqual(few.play().phase, "breaking")
        few.case.look(SHOP, few.detective, few.copies, now=100 + plan.SLOW + 1)
        few.obey()
        self.assertTrue(few.case.look(SHOP, few.detective, few.copies, now=102 + plan.SLOW))
        alone = World(truth="link checkout payment closed")
        recorded = {**SHOP, "state": {**SHOP["state"], "recorded": 100}}
        self.assertEqual(alone.play(shop=recorded, detective={"state": {"phase": "reading"}}).phase, "breaking")
        alone.case.look(recorded, {}, alone.copies, now=101 + plan.THINK)
        self.assertEqual(alone.case.phase, "stopped")

    def test_a_copy_that_was_never_ill_proves_no_fix(self):
        """Breaking it failed, nobody noticed, and the healthy copy then counted as healed by the fix."""
        world = World(heals=("undo",))
        obey = world.obey

        def half():
            obey()
            for files in world.copies.values():
                for k in [k for k in files if k.endswith("+restart")]:
                    files[k] = {"went": "could not be done: x", "minutes": minutes({}, 4)}
                    files[k.replace("+", ":")]["minutes"] = minutes({}, 12)
        world.obey = half
        case = world.play(looks=30)
        self.assertNotEqual(next(f for f in case.fixes if f["id"] == "restart")["result"], "helped")
        self.assertEqual((case.phase, case.plan["recommended"]), ("asking", "undo"))

    def test_a_lost_copy_is_not_a_fix_that_failed(self):
        """The copy that proved it dies, and no other is ready yet: Pager used to stop with "taking it away doesn't heal the copy". """
        def lost():
            world = World(n=4)
            world.case.expected = 11
            while not world.case.cause:
                world.play(looks=1)
            proof = world.case.fixes[0]["copy"]
            for k in [k for k in world.copies[proof] if ":" in k]:
                del world.copies[proof][k]
            world.copies[proof]["state"] |= {"phase": "lost"}
            world.case.control = {"copy": "copy-4"}                # not free again yet
            return world, proof
        world, proof = lost()
        self.assertFalse(world.case.look(SHOP, world.detective, world.copies, now=100), world.case.why)
        world.copies |= {f"copy-{i}": {"state": {"phase": "ready", "started": 0, "done": {}}} for i in range(5, 12)}
        case = world.play()
        self.assertEqual((case.phase, case.fixes[0]["result"]), ("asking", "helped"))
        self.assertNotEqual(case.fixes[0]["copy"], proof)
        world, _ = lost()
        world.case.look(SHOP, world.detective, world.copies, now=101 + plan.SLOW)
        self.assertEqual(world.case.why, "no copy was left to see whether taking it away heals")

    def test_a_gap_in_the_shops_own_reading_says_nothing_about_the_copies(self):
        world, gap = World(), {**SHOP, "window": {"minutes": {p: s for p, s in SHOP["window"]["minutes"].items() if p != "shipping"}}}
        world.play(looks=2)
        world.case.look(gap, world.detective, world.copies, now=100)
        self.assertEqual(world.case.unlike, {})

    def test_a_run_plays_once(self):
        import os
        from unittest import mock
        from pager_oncall import wire
        with mock.patch.dict(os.environ, {"GITHUB_RUN_ATTEMPT": "2", "GITHUB_RUN_ID": "7", "GITHUB_REPOSITORY": "a/b"}):
            self.assertRaises(SystemExit, wire.here, "production")

    def test_too_few_copies_still_come_to_an_end(self):
        self.assertIn(World(n=3).play(looks=30).phase, ("asking", "stopped"))

    def test_a_yes_belongs_to_one_plan(self):
        p = World().play().plan
        p["fixes"][0]["remedy"]["part"] = "checkout"
        self.assertNotEqual(plan.fingerprint(p), p["fingerprint"])


class Speaking(unittest.TestCase):
    def test_an_order_alone_is_news(self):
        """1 Jan 2027, run 53128196302: the second copy of a suspect was ordered and nobody was told, because the message shared its lists with the case."""
        w = World()
        w.case.look(SHOP, {"state": {"phase": "reading"}}, w.copies, now=100)
        told = message(w.case)
        w.case.suspects[0]["verdict"] = "close"
        told["state"]["suspects"][0]["verdict"] = "close"
        w.case.break_copies(w.copies)
        self.assertEqual(len(w.case.suspects[0]["copies"]), 2)
        self.assertNotEqual(message(w.case), told)


class Comparing(unittest.TestCase):
    def test_same_and_different(self):
        self.assertEqual(compare(minutes(BAD_RELEASE), minutes(BAD_RELEASE))["distance"], 0)
        self.assertGreater(compare(minutes(BAD_RELEASE), minutes(NOT_QUOTE))["distance"], .55)
        self.assertTrue(compare(minutes(BAD_RELEASE), minutes({}))["calm"])

    def test_a_sign_just_under_the_line_is_not_its_opposite(self):
        """The first live run: accounts lost the same third of their calls in both, but the real shop's quiet minutes were bumpier, so only the copy's loss left its normal."""
        calls = lambda calm, then: {"accounting": {"traffic": {"calm": calm, "trouble": then}}}
        bumpy, even = calls([56, 60, 60, 81, 77, 72, 72, 56], [33, 40, 37, 49, 40, 51, 60, 55]), calls([64, 69, 68, 64, 72, 68, 67, 64], [36, 44, 32, 42, 41, 41, 43, 44])
        both = compare(bumpy, even)
        self.assertEqual((both["signs"][0]["real"], both["of"], both["held"]), (None, 1, 1))
        self.assertLess(both["distance"], .2)
        self.assertEqual(compare(calls([66] * 8, [66] * 8), even)["distance"], 1)          # nothing happened there: as different as before
        self.assertEqual(compare(calls([66] * 8, [80] * 8), even)["distance"], 1)          # and the other way round is no nearer than nothing

    def test_the_marks_hold_on_the_runs_of_step_2(self):
        """All 18 broken runs against each other, at step 2's length and at those of a live run. Each run is once the real shop; each other run with the same fault once the copy."""
        runs = {n: m for n, m in recorded("step2/minutes.json", "step2/took.json").items() if not n.startswith(("none", "quote-same"))}
        fault, hard, got = (lambda n: n.rsplit("-", 1)[0]), {"quote-release", "quote-cpu"}, {}
        at = {"quote-release": ["quote"], "quote-cpu": ["quote"], "payment-release": ["payment"], "payment-link": ["checkout", "payment"], "recommendation-memory": ["recommendation"], "database-slow": ["astronomy-db"]}
        for calm, trouble in ((10, 12), (8, 8), (8, 7)):
            cut = {n: {p: {s: {"calm": v["calm"][-calm:], "trouble": v["trouble"][:trouble]} for s, v in signals.items()} for p, signals in m.items()} for n, m in runs.items()}
            far = {(a, b): compare(cut[a], cut[b], accused=at[fault(b)]) for a in cut for b in cut if a != b}
            same = [c["distance"] for (a, b), c in far.items() if fault(a) == fault(b)]
            other = [c["distance"] for (a, b), c in far.items() if fault(a) != fault(b) and {fault(a), fault(b)} != hard]
            self.assertLessEqual(max(same), SAME)
            self.assertGreater(min(other), SAME)
            self.assertLess(max(c["apart"] or 0 for (a, b), c in far.items() if fault(a) == fault(b)), 0.16)                  # the accused part itself: far from the mark on both sides
            self.assertGreater(min(c["apart"] for (a, b), c in far.items() if {fault(a), fault(b)} == hard), 0.7)
            for real, copy in far:
                if fault(real) != fault(copy):
                    continue
                for among in (True, False):                   # with the true cause among the suspects, and without it
                    found = {fault(o): [far[real, o]] for o in cut if fault(o) != fault(real)} | ({fault(real): [far[real, copy]]} if among else {})
                    cause = verdicts(found)["cause"]
                    k = ("quote" if fault(real) in hard else "rest", among, "right" if cause == fault(real) else "none" if cause is None else "wrong")
                    got[k] = got.get(k, 0) + 1
        self.assertEqual(got, {("rest", True, "right"): 72, ("rest", False, "none"): 72, ("quote", True, "right"): 36, ("quote", False, "none"): 36})


    def test_the_right_part_with_another_trouble_is_not_the_cause(self):
        """Everybody around it suffers alike, but half the calls of one are slow and only the slowest few of the other's."""
        around = {"checkout": {"p95": 900, "p75": 800, "p50": 700}, "shipping": {"p95": 800, "p75": 700, "p50": 600}}
        few, all_ = minutes(around | {"quote": {"p95": 900}}), minutes(around | {"quote": {"p95": 900, "p75": 900, "p50": 900}})
        self.assertEqual(compare(few, few, accused=["quote"])["apart"], 0)
        self.assertIsNone(compare(few | {"quote": minutes({})["quote"]}, few | {"quote": minutes({})["quote"]}, accused=["quote"])["apart"])       # as quick as ever in both: it can't be asked
        self.assertEqual(compare(all_, all_, accused=["quote"])["apart"], 0)
        found = compare(few, all_, accused=["quote"])
        self.assertGreater(found["apart"], OWN)
        alike = found | {"distance": .1}
        self.assertEqual((verdicts({"a": [alike]})["cause"], verdicts({"a": [alike]})["why"], verdicts({"a": [alike]})["each"]), (None, "part", {"a": "part"}))
        self.assertEqual(verdicts({"a": [alike], "b": [alike | {"apart": None, "distance": .2}]})["cause"], "b")      # and it doesn't stand in the way of the right one

    def test_as_slow_but_for_another_reason_is_not_the_cause(self):
        """Just as slow, call for call. But one stands waiting for the processor, and the other only takes its time."""
        slow = {"checkout": {"p95": 900, "p75": 800, "p50": 700}, "quote": {"p95": 900, "p75": 900, "p50": 900}}
        shop = minutes(slow)
        def stood(share):
            return shop | {"quote": shop["quote"] | {"waits_cpu": {"calm": [.001] * 8, "trouble": share}}}
        starved, lazy = stood([.25] * 8), stood([.002] * 8)
        self.assertEqual(compare(starved, stood([.21] * 8), accused=["quote"])["apart"], 0)                    # four in a hundred is less than it takes to tell
        self.assertEqual(compare(lazy, lazy, accused=["quote"])["apart"], 0)
        for a, b in ((starved, lazy), (lazy, starved)):
            got = compare(a, b, accused=["quote"])
            self.assertEqual((got["own"][0]["signal"], got["distance"]), ("waits_cpu", 0))                     # everybody else sees no difference at all
            self.assertGreater(got["apart"], .9)
            self.assertEqual(verdicts({"s": [got]})["cause"], None)
        self.assertEqual(compare(starved, minutes(slow), accused=["quote"])["apart"], 0)                       # a recording from before it was measured: not asked
        self.assertEqual(compare(starved, stood([None] * 6 + [.25] * 2), accused=["quote"])["apart"], 0)       # two minutes are too few


class Alike(unittest.TestCase):
    """Was the copy like the shop before it was broken?"""
    runs = recorded("step2/minutes.json", "step2/took.json") | {f"fresh {k}": v for k, v in recorded("live/fresh-1-minutes.json", "live/fresh-1-took.json").items()}

    def test_healthy_shops_on_other_machines_are_alike(self):
        for a, b in combinations(self.runs, 2):
            self.assertEqual(unlike(self.runs[a], self.runs[b]), [], (a, b))

    def test_a_copy_that_was_ill_before_is_found(self):
        """Every recorded trouble, put in the place of the calm."""
        shop = self.runs["none-1"]
        for name, run in self.runs.items():
            if "none" not in name and "quote-same" not in name:
                self.assertTrue(unlike(shop, {p: {s: {"calm": v["trouble"][:8]} for s, v in by.items()} for p, by in run.items()}), name)

    def test_fewer_visitors_a_missing_part_and_another_version_are_found(self):
        shop, copy = self.runs["none-1"], self.runs["none-2"]
        few = {p: {s: {"calm": [x and x * .6 if s == "traffic" else x for x in v["calm"]]} for s, v in by.items()} for p, by in copy.items()}
        self.assertEqual({u["what"] for u in unlike(shop, few)}, {"calls"})
        self.assertEqual([(u["part"], u["copy"]) for u in unlike(shop, {p: by for p, by in copy.items() if p != "email"})], [("email", 0.0)])
        here, there = {"cart": "cart:2", "payment": "payment:9"}, {"cart": "cart:1", "payment": "payment:8"}
        self.assertEqual(unlike(shop, copy, here, there, ["payment"]), [{"part": "cart", "what": "version", "real": "cart:2", "copy": "cart:1"}])

    def test_such_a_copy_does_not_count_and_another_takes_its_place(self):
        def play(n):
            world, looks = World(n=n), 0
            while looks < 20 and not world.case.look(SHOP, world.detective, world.copies, now=100):
                world.obey()
                for k, r in world.copies["copy-1"].items():
                    if k.startswith("result-"):
                        r["minutes"]["shipping"]["traffic"]["calm"] = [30] * 8
                looks += 1
            return world.case
        case = play(11)
        self.assertEqual((case.phase, list(case.unlike)), ("asking", ["copy-1"]))
        self.assertNotIn("copy-1", [c for s in case.suspects for c in s["copies"]] + [f["copy"] for f in case.fixes])
        self.assertEqual(play(1).why, "no copy was like the shop to begin with")


class Hands(unittest.TestCase):
    def test_only_what_is_on_the_list(self):
        for said in ({"kind": "rm -rf"}, {"kind": "change", "part": "nobody"}, {"kind": "change", "part": "cart"}, {"kind": "link", "part": "quote", "to": "payment"}, {"kind": "store", "part": "cart"}, {}):
            self.assertIsNone(experiments.checked(said, SHOP["state"]["changes"], {})[0], said)
        for r in ({"verb": "delete", "part": "cart"}, {"verb": "scale", "part": "cart", "n": 40}, {"verb": "undo", "part": "kube-system"}, {"verb": "open", "part": "cart", "to": "; rm"}):
            self.assertRaises(ValueError, remedies.checked, r)

    def test_a_part_the_shop_does_not_have_is_called_out(self):
        """The first live run: the small model blamed a database this shop has never had."""
        why = lambda part, **e: experiments.checked({"kind": "none"} | e, SHOP["state"]["changes"], {}, part)[1]
        self.assertEqual(why("orders-db"), "the shop has no part called “orders-db”")
        self.assertIn("not what could have caused it", why("checkout-service"))
        self.assertEqual(experiments.checked({"kind": "change", "part": "Payment service"}, SHOP["state"]["changes"], {})[0]["part"], "payment")
        self.assertIsNone(experiments.checked({"kind": "down", "part": "service"}, [], {})[0])

    def test_evidence_that_was_never_opened(self):
        """The first live run: "logs show..., traces confirm...", after six questions, none of them for a log or a trace."""
        mind = {"asked": [{"tool": "execute_prometheus_range_query", "went": "success"}, {"tool": "kubernetes_jq_query", "went": "success"}, {"tool": "grafana_loki_query", "went": "error"}],
                "answer": {"suspects": [{"why": "Logs show checkout timing out; traces confirm it"}], "report": "A rollout of the catalog."}}
        self.assertEqual(plan.unopened(mind), ["logs", "traces"])
        mind["asked"] += [{"tool": "grafana_loki_query", "went": "success"}, {"tool": "tempo_search_traces_by_query", "went": "no_data"}]
        self.assertEqual(plan.unopened(mind), ["traces"])
        self.assertEqual(plan.unopened({"asked": []}), [])

    def test_every_cause_has_six_fixes_from_the_list(self):
        for said in ({"kind": "change", "part": "payment"}, {"kind": "link", "part": "checkout", "to": "payment", "how": "slow"}, {"kind": "store", "part": "astronomy-db"}, {"kind": "down", "part": "quote"},
                     {"kind": "limit", "part": "payment", "what": "memory"}):
            e, why = experiments.checked(said, SHOP["state"]["changes"], SHOP["state"]["usual"])
            fixes = remedies.tries(e, ["checkout"])
            self.assertEqual((len(fixes), len({f["id"] for f in fixes})), (6, 6), why)
            [remedies.checked(f) for f in fixes]
            if e["kind"] == "link":
                self.assertEqual(fixes[0]["verb"], "reset", "a slow line isn't blocked: looking for what blocks it finds nothing, and it could never be proven")
            self.assertEqual([f["verb"] for f in fixes if f["verb"] == "undo" and not f.get("only")], ["undo"] if e["kind"] == "change" else [], "only what was changed in the shop can be undone there")

    def test_a_limit_named_in_other_words_is_the_change_that_set_it(self):
        """Named twice, it would look like two causes that can't be told apart."""
        new = change("recommendation", words="the new memory limit of suggestions")
        said = {"kind": "limit", "part": "recommendation", "what": "memory"}
        self.assertEqual(experiments.key(experiments.checked(said, [new], {})[0]), "change recommendation")
        self.assertEqual(experiments.key(experiments.checked(said, [change("recommendation")], {"recommendation": {"memory": 5e7}})[0]), "limit recommendation memory")

    def test_the_processor_is_given_back_and_can_be_taken_again(self):
        """Nothing in the cluster's history tells of this limit, so there is no release to go back to."""
        class Bench:
            now, box, sh = "1500 1000000", staticmethod(lambda part: "abc"), None
            def node(self, cmd): return self.now + "\n"
            def processor(self, part, share): self.now = share
        bench, e = Bench(), {"kind": "limit", "part": "quote", "what": "processor", "words": ""}
        back = remedies.way_back(bench, remedies.tries(e, [])[0])
        remedies.do(bench, remedies.tries(e, [])[0])
        self.assertEqual(bench.now, remedies.FREE)
        remedies.do(bench, back)
        self.assertEqual(bench.now, "1500 1000000")
        self.assertRaises(ValueError, remedies.checked, back | {"share": "1; rm -rf /"})

    def test_the_page_on_github_gives_the_words_the_gate_takes(self):
        from unittest import mock
        from pager_oncall import page, production
        case = World().play()
        words = page.page(case.told()).split("```")[1].strip()
        shop = production.Shop.__new__(production.Shop)
        shop.state = {"shop": "this one", "changes": SHOP["state"]["changes"], "selling": 0}
        with mock.patch.object(production.changes, "seen", lambda *_: SHOP["state"]["changes"]):
            self.assertEqual(shop.allowed(case.plan, words)["id"], case.plan["recommended"])
        named = [line for line in page.page(case.told()).splitlines() if line.startswith("|") and "`" in line]
        self.assertEqual(len(named), sum(f["result"] == "helped" for f in case.plan["fixes"] if f["remedy"]), "only what healed a copy has a name to ask for")
        stopped = page.page(World(truth="slow frontend 300").play().told())
        self.assertIn("Nothing was changed in the shop", stopped)
        self.assertNotIn("```", stopped)
        self.assertEqual(page.plain("a|b `c` [d](e)\n<f>"), "ab c d(e) f")
        self.assertIn("No other trouble in card payments was tried", page.page(case.told()), "it says what it doesn't know, here too")
        from pager_oncall import pager
        self.assertLess(pager.LIMIT, 60 * production.PATIENCE, "the shop still listens when Pager gives up")

    def test_the_gate_lets_nothing_be_undone_that_was_not_changed(self):
        """Live, a Yes to "undo the limit" would have rolled back an innocent release of the same part."""
        from unittest import mock
        from pager_oncall import production
        shop = production.Shop.__new__(production.Shop)
        shop.state = {"shop": "this one", "changes": SHOP["state"]["changes"], "selling": 0}
        p = World().play().plan
        yes = lambda p, fix="undo": shop.allowed(p, f"yes {fix} {p['fingerprint']}")
        with mock.patch.object(production.changes, "seen", lambda *_: SHOP["state"]["changes"]):
            self.assertEqual(yes(p)["id"], "undo")
            self.assertRaisesRegex(PermissionError, "didn't heal", yes, p, "restart")
            self.assertRaisesRegex(PermissionError, "never tried", yes, p, "nothing")
            # The plan says that it happened in the shop. The shop's own list has the last word.
            shop.state["changes"] = [c for c in SHOP["state"]["changes"] if c["part"] != "payment"]
            self.assertRaisesRegex(PermissionError, "no such change", yes, p)
            # A run pressed again: another shop, with the plan and the Yes of the first one still lying there.
            shop.state |= {"changes": SHOP["state"]["changes"], "shop": "another one"}
            self.assertRaisesRegex(PermissionError, "another shop", yes, p)
            forged = {**p, "shop": "another one"}
            self.assertRaisesRegex(PermissionError, "belong", yes, forged)
            shop.state["shop"] = "this one"
            made_up = {**p, "cause": {**p["cause"], "named": False}}
            self.assertRaisesRegex(PermissionError, "no such change", yes, made_up | {"fingerprint": plan.fingerprint(made_up)})
            self.assertRaisesRegex(PermissionError, "belong", yes, made_up)

    def test_a_fix_that_gets_stuck_is_taken_out_again(self):
        """The fix went in and its pods never came up: the way back was only worked out afterwards, so the screen said there was nothing to put back."""
        import time as clock
        from unittest import mock
        from pager_oncall import production
        ran: list[str] = []

        class Bench:
            def sh(self, cmd):
                ran.append(cmd)
                if cmd.startswith("kubectl get deploy/"):
                    return json.dumps({"metadata": {"annotations": {changes.REVISION: "5"}}, "spec": {"replicas": 1, "template": {"spec": {"containers": [{"resources": {"limits": {"memory": "100Mi"}}}]}}}})
                if "--to-revision" not in cmd and "rollout status" in cmd:
                    raise RuntimeError("timed out waiting for the condition")
                return ""

            def say(self, *_):
                pass
        p, shop, told = World().play().plan, production.Shop.__new__(production.Shop), []
        shop.run, shop.state = "7", {"shop": "this one", "changes": SHOP["state"]["changes"], "selling": 0, "began": 0}
        shop.heard = lambda: {"plan": p}
        shop.answered = lambda: ("approved", p, {"by": "someone", "said": f"yes undo {p['fingerprint']}"})
        shop.still_broken, shop.judged = lambda: True, lambda at: {"result": "no change"}
        shop.mark = lambda phase=None, **more: (told.append(phase), shop.state.update(more))
        with mock.patch.object(production, "bench", Bench()), mock.patch.object(production.changes, "seen", lambda *_: SHOP["state"]["changes"]), mock.patch.object(clock, "sleep", lambda _: None):
            shop.wait_and_apply()
        self.assertEqual(told[-3:], ["watching", "undoing", "undone"])
        # Prometheus doesn't answer once: the fix mustn't stay in because of that. If it never answers, a fix nobody saw heal is taken out too.
        for silent in (1, 10 ** 6):
            told.clear()
            left = [silent]

            def judged(_, left=left):
                left[0] -= 1
                if left[0] >= 0:
                    raise OSError("timed out")
                return {"result": "no change"}
            shop.judged = judged
            with mock.patch.object(production, "bench", Bench()), mock.patch.object(production.changes, "seen", lambda *_: SHOP["state"]["changes"]), mock.patch.object(clock, "sleep", lambda _: None):
                shop.wait_and_apply()
            self.assertEqual(told[-3:], ["watching", "undoing", "undone"])
            self.assertEqual(shop.state["outcome"]["result"], "void" if silent > 1 else "no change")
        self.assertIn("could not be carried out", shop.state["fix"]["went"])
        self.assertIn("kubectl rollout undo deploy/payment --to-revision=5", ran[-1])
        for r in remedies.tries({"kind": "change", "part": "payment", "words": "x"}, []):
            if back := remedies.way_back(Bench(), r):
                remedies.checked(back)

    def test_what_changed(self):
        rs = lambda n, at, **c: {"metadata": {"ownerReferences": [{"uid": "u"}], "annotations": {changes.REVISION: str(n)}, "creationTimestamp": at}, "spec": {"template": {"spec": {"containers": [{"name": "payment", **c}]}}}}
        d = {"items": [{"metadata": {"name": "payment", "uid": "u"}, "status": {}}]}
        got = changes.changes(d, {"items": [rs(2, "2027-01-01T10:09:00Z", image="shop/payment:3.2.1"), rs(1, "2027-01-01T09:00:00Z", image="demo:3.2.0-payment")]}, changes.when("2027-01-01T10:00:00Z"))
        self.assertEqual([(c["words"], c["patch"]["fields"]) for c in got], [("release 3.2.1 of card payments", {"image": "shop/payment:3.2.1"})])
        limits = lambda mb: {"resources": {"limits": {"memory": mb}}}
        got = changes.changes(d, {"items": [rs(1, "2027-01-01T09:00:00Z", image="a", **limits("500Mi")), rs(2, "2027-01-01T10:09:00Z", image="a", **limits("110Mi"))]}, 0)
        self.assertEqual((got[0]["words"], got[0]["detail"]), ("the new memory limit of card payments", "500 MB to 110 MB"))
        env = lambda **e: {"env": [{"name": k, "value": v} for k, v in e.items()]}
        got = changes.changes(d, {"items": [rs(1, "2027-01-01T09:00:00Z", image="a", **env(RETRIES="3", URL="x")), rs(2, "2027-01-01T10:09:00Z", image="a", **env(URL="x"))]}, 0)
        self.assertEqual([(c["words"], c["patch"]["fields"]) for c in got], [("the new setting of card payments", {"env": [{"name": "RETRIES", "$patch": "delete"}]})])      # one that is gone is a change too

    def test_the_shelf_gives_nothing_away(self):
        kinds = {outages.shelf(str(r))["payment"]["3.2.1"] for r in range(40)}
        self.assertEqual(kinds, {"bug", "harmless"})
        self.assertEqual(outages.shelf("5"), outages.shelf("5"))

    def test_the_last_change_is_not_always_the_bad_one(self):
        """Otherwise "undo the last change" would be as good as any proof. But a harmless release of the part that was hit never comes after the outage: its new pod would heal it."""
        done = []
        class Bench:
            def release(self, part, tag): done.append(part)
            def sh(self, cmd): done.append("email")
        for outage, part in outages.SERVICE.items():
            last = []
            for r in range(60):
                done.clear()
                two = outages.beside(Bench(), outage, str(r))
                [what() for _, what in two]
                self.assertEqual((len(set(done)), [m for m, _ in two]), (2, sorted({m for m, _ in two})))
                hit = [m for (m, _), p in zip(two, done, strict=True) if p == part]
                self.assertTrue(all(m < outages.OUTAGE_AT for m in hit), outage)
                self.assertEqual(bool(hit), outage in ("line", "processor"))
                last.append(two[-1][0] > outages.OUTAGE_AT)
            self.assertEqual(set(last), {True, False}, outage)


class Telling(unittest.TestCase):
    def test_machines_hear_each_other(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            there = Path(d) / "there.git"
            subprocess.run(["git", "init", "-q", "--bare", str(there)], check=True)
            a, b = Wire("9", "copy-1", str(there), folder=Path(d) / "a"), Wire("9", "pager", str(there), folder=Path(d) / "b")
            self.assertEqual(b.hear(), {})
            self.assertTrue(a.say(state={"phase": "ready"}))
            self.assertTrue(a.say(state={"phase": "café"}, picture=[1, None]))
            self.assertEqual(b.hear(), {"copy-1": {"state": {"phase": "café"}, "picture": [1, None]}})
            self.assertEqual(b.hear("production"), b.hear())

    def test_a_planted_key_is_nowhere_in_the_diary(self):
        """Keys in every place a real shop could have one; then every object git holds is searched."""
        keys = ["hunter2-Zx81", "correct horse", "gh" + "p_" + "a1B2" * 9, "AK" + "IA" + "Q7" * 8, "ey" + "JhbGciOiJIUzI1.eyJzdWIiOiIxMjM0.c2lnbmF0dXJl", "q8Zr5tPw"]
        env = lambda **e: [{"name": k, "value": v} for k, v in e.items()]
        box = lambda n, **c: {"metadata": {"ownerReferences": [{"uid": "u"}], "annotations": {changes.REVISION: str(n)}, "creationTimestamp": f"2027-01-01T10:0{n}:00Z"},
                              "spec": {"template": {"spec": {"containers": [{"name": "payment", "image": "a", **c}]}}}}
        shop = lambda part: {"items": [{"metadata": {"name": part, "uid": "u"}, "status": {}}]}
        got = [changes.changes(shop("payment"), {"items": [box(1), box(2, **c)]}, 0)[0] for c in (
            {"env": env(**{"DB_PASSWORD": keys[0]})}, {"env": env(GREETING="correct horse")}, {"args": ["--token=" + keys[2]]}, {"env": env(DB="postgres://shop:q8Zr5tPw@db:5432/shop")}, {"env": env(RETRIES="3", QUOTE_ADDR="quote:8090")},
            {"args": ["--requirepass", "q8Zr5tPw"]}, {"args": ["--requirepass", "sesame"]}, {"command": ["sh", "-c", "redis-server --requirepass q8Zr5tPw"]}, {"env": env(PGPASSWORD="83114027", DBPASS="sesame", dbPassword="sesame", clientSecret="sesame", accessToken="sesame", SSH_KEY="sesame")},
            {"command": ["/usr/bin/redis-server", "--port=6380", "--verbose"]})]
        self.assertEqual([c.get("kept") for c in got], [["DB_PASSWORD"], ["GREETING"], ["args"], ["DB"], None, ["args"], ["args"], ["command"], ["PGPASSWORD", "DBPASS", "dbPassword", "clientSecret", "accessToken", "SSH_KEY"], None])
        keys += ["83114027", "sesame"]
        from pager_oncall.hush import harmless, plain
        for command in (["mysqladmin", "ping", "-pq8Zr5tPwXy19"], ["mysql", "-psesame"], ["tool", "-k", "sesame"], ["tool", "--sig=sesame"], ["tool", "--mode", "sesame"], ["tool", "--mode=sesame"]):
            self.assertFalse(harmless(command), command)
        self.assertTrue(harmless(["node", "--port", "8080", "--verbose", "--addr=quote:8090", "serve"]))
        self.assertFalse(any(plain(n, v) for n, v in (("SALT", "sesame"), ("HASH_SALT", "83114027"), ("DBPIN", "1234"), ("USERPIN", "sesame"))))
        notes = ["Loki: login failed for postgres://shop:q8Zr5tPw@db:5432", f"Authorization: Bearer {keys[4]}", f"using {keys[3]}", {"password": "correct horse"}, f"password={keys[0]} refused"]
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            there = Path(d) / "there.git"
            subprocess.run(["git", "init", "-q", "--bare", str(there)], check=True)
            Wire("9", "production", str(there), folder=Path(d) / "a").say(state={"changes": got}, notes=notes)
            git = lambda *a, **k: subprocess.run(["git", "-C", str(there), *a], capture_output=True, check=True, **k).stdout
            said = git("cat-file", "--batch", "--batch-all-objects").decode(errors="replace")
        self.assertIn("quote:8090", said)
        self.assertEqual([k for k in keys if k in said], [])


    def test_the_opened_letter_still_fits_its_seal(self):
        """It went through the same search for keys, and its random word was called "salt": kept back, so nobody could have checked the seal."""
        import hashlib
        from pager_oncall.hush import hush
        seal, letter = outages.seal("line")
        self.assertEqual(hashlib.sha256(json.dumps(hush(letter), sort_keys=True).encode()).hexdigest(), seal)


class Window(unittest.TestCase):
    """Only our own page on this PC may press Yes."""

    def setUp(self):
        self.said = []
        outer = self

        class Fake:
            def answer(self, run, fix, fingerprint):
                outer.said.append((run, fix, fingerprint))
                return {"said": "yes"}

            def runs(self):
                return []
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), window.handler(Fake(), {"127.0.0.1:5200"}))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def ask(self, method, path, body=None, **headers):
        line = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        line.putrequest(method, path, skip_host=True)
        for k, v in {"Host": "127.0.0.1:5200", "Content-Length": str(len(body or "")), **headers}.items():
            line.putheader(k.replace("_", "-"), v)
        line.endheaders((body or "").encode())
        return line.getresponse().status

    def test_who_may_say_yes(self):
        yes, path = json.dumps({"yes": "undo", "fingerprint": "a" * 16}), "/live/run/7/answer"
        ours = {"Origin": "http://127.0.0.1:5200", "X_Pager": "1"}
        self.assertEqual(self.ask("POST", path, yes), 403)
        self.assertEqual(self.ask("POST", path, yes, Origin="https://elsewhere.example", X_Pager="1"), 403)
        self.assertEqual(self.ask("POST", path, yes, Origin="http://127.0.0.1:5200"), 403)
        self.assertEqual(self.ask("POST", path, yes, **(ours | {"Host": "elsewhere.example"})), 403)
        self.assertEqual(self.said, [])
        self.assertEqual(self.ask("POST", path, yes, **ours), 200)
        self.assertEqual(self.said, [("7", "undo", "a" * 16)])

    def test_reading(self):
        self.assertEqual(self.ask("GET", "/live/runs"), 200)
        self.assertEqual(self.ask("GET", "/live/runs", Host="elsewhere.example"), 403)
        self.assertEqual(self.ask("GET", "/live/run/../../x"), 404)


if __name__ == "__main__":
    unittest.main()
