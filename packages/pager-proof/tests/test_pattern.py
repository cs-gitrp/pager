import random
import unittest
from pager_proof.pattern import Cell, cell, cell_gap, distance, pattern, signals, swapped
from pager_proof.repeat import auc, judge, names_only, shop_only

TARGET = {"a": "s1", "b": "s3", "c": "s1"}


def noisy(level, n, rng, spread=0.05):
    return [level * (1 + rng.uniform(-spread, spread)) for _ in range(n)]


def fake_run(fault, seed):
    """Five services; a fault moves some of them, later ones later."""
    rng, series = random.Random(seed), {}
    hit = {"a": {"s1": 0, "s2": 1, "frontend": 2}, "b": {"s3": 0, "frontend": 1}, "c": {"s1": 0, "s4": 3, "frontend": 4}}.get(fault, {})
    for s in ("s1", "s2", "s3", "s4", "frontend"):
        slow = noisy(100, 12, rng)
        if s in hit:
            slow = [x * 6 if m >= hit[s] else x for m, x in enumerate(slow)]
        series[s] = {"slowness": {"calm": noisy(100, 10, rng), "trouble": slow},
                     "traffic": {"calm": noisy(40, 10, rng), "trouble": noisy(40, 12, rng)}}
    return f"{fault}-{seed}", fault, pattern(series)


def full(**changed):
    """Three runs of each fault and three left alone; full(b=[...]) replaces a group."""
    groups = {f: [fake_run(f, s) for s in range(3)] for f in ("a", "b", "c", "none")}
    groups.update(changed)
    return [r for g in groups.values() for r in g]


def ask(runs, shuffles=100):
    return judge(runs, shuffles=shuffles, target=TARGET, controls=("none",))


class Pattern(unittest.TestCase):
    def test_flat_stays_out(self):
        self.assertIsNone(cell("errors", [0] * 10, [0] * 12))
        self.assertIsNone(cell("slowness", [100, 104, 98, 101, 99], [103, 97, 102, 100]))

    def test_one_odd_minute_is_not_a_failure(self):
        self.assertIsNone(cell("slowness", [100] * 10, [100, 900, 100, 100]))

    def test_direction_and_onset(self):
        up = cell("errors", [0] * 10, [0, 0, .3, .3, .3])
        self.assertEqual((up.direction, up.onset), (1, 2))
        self.assertAlmostEqual(up.size, .3)
        down = cell("traffic", [40] * 10, [40, 1, 0, 0])
        self.assertEqual((down.direction, down.onset), (-1, 1))

    def test_missing_minutes(self):
        self.assertIsNone(cell("errors", [None] * 10, [1, 1, 1]))
        self.assertEqual(cell("errors", [0] * 10, [None, .5, .5]).onset, 1)

    def test_a_restart_counts_at_once(self):
        self.assertEqual(cell("restarts", [0] * 10, [0, 1, 1]).onset, 1)

    def test_a_fresh_pod_with_less_memory_is_not_a_failure(self):
        mb = 2 ** 20
        self.assertIsNone(cell("memory", [200 * mb] * 10, [100 * mb] * 5))
        self.assertEqual(cell("memory", [100 * mb] * 10, [100 * mb, 200 * mb, 200 * mb]).direction, 1)

    def test_a_few_milliseconds_are_not_slowness(self):
        self.assertIsNone(cell("slowness", [1.9] * 10, [4, 8, 9.5, 4]))

    def test_size_means_size(self):
        """One second and ten seconds must not look alike, and a noisier calm must not shrink the same failure."""
        one, ten = cell("slowness", [50] * 10, [1000] * 5), cell("slowness", [50] * 10, [10000] * 5)
        self.assertEqual(cell_gap("slowness", one, ten), .5)
        rough = cell("slowness", [45, 55, 40, 60, 50, 50, 44, 57, 52, 48], [1000] * 5)
        self.assertLess(cell_gap("slowness", one, rough), .02)

    def test_slowness_rests_on_enough_calls(self):
        def raw(n, now=None):
            part = lambda v: {"calm": [v] * 10, "trouble": [v] * 5}
            return {"traffic": {"calm": [n] * 10, "trouble": [n if now is None else now] * 5}, "p95": part(95), "p75": part(75), "p50": part(50), "errors": part(0)}
        for n, value in ((400, 95), (25, 75), (12, 50)):
            self.assertEqual(signals(raw(n))["slowness"]["calm"][0], value)
        self.assertNotIn("slowness", signals(raw(6)))
        self.assertEqual(signals(raw(25, now=2))["slowness"]["trouble"], [None] * 5)
        self.assertEqual(signals(raw(25, now=2))["errors"]["trouble"], [None] * 5)

    def test_gap(self):
        a = Cell(1, 4.0, 1)
        self.assertEqual(cell_gap("slowness", a, a), 0)
        self.assertEqual(cell_gap("slowness", a, None), 1)
        self.assertEqual(cell_gap("slowness", a, Cell(-1, 4.0, 1)), 1)
        self.assertTrue(0 < cell_gap("slowness", a, Cell(1, 5.0, 2)) < 1)

    def test_order(self):
        a = {("x", "errors"): Cell(1, .4, 0), ("y", "errors"): Cell(1, .4, 3)}
        b = {("x", "errors"): Cell(1, .4, 3), ("y", "errors"): Cell(1, .4, 0)}
        self.assertEqual(swapped(a, a), 0)
        self.assertEqual(swapped(a, b), 1)
        self.assertEqual(distance(a, a), 0)
        self.assertEqual(distance(a, {}), 1)

    def test_two_that_show_nothing_are_not_the_same(self):
        self.assertEqual(distance({}, {}), 1)
        self.assertEqual(names_only({}, {}), 1)


class Judge(unittest.TestCase):
    def test_auc(self):
        self.assertEqual(auc([1, 2], [3, 4]), 1)
        self.assertEqual(auc([3, 4], [1, 2]), 0)
        self.assertEqual(auc([1], [1]), 0.5)

    def test_tells_faults_apart(self):
        r = ask(full(), 300)
        self.assertEqual(r["verdict"], "passed", r)
        self.assertLess(r["shuffled_best"], r["score"])

    def test_fails_when_nothing_repeats(self):
        """Labels that say nothing about what happened must not pass."""
        mixed = {f: [(f"{f}-{s}", f, fake_run("abc"[s], s)[2]) for s in range(3)] for f in "abc"}
        r = judge(full(**mixed), shuffles=300, target=dict.fromkeys("abc", "frontend"), controls=("none",))
        self.assertEqual(r["verdict"], "failed", r)

    def test_a_noisy_calm_copy_fails_it(self):
        r = ask(full(none=[fake_run("none", 0), fake_run("none", 1), ("none-2", "none", fake_run("a", 9)[2])]))
        self.assertEqual(r["verdict"], "failed")

    def test_stray_cells_are_counted_over_all_calm_copies(self):
        one = {("s4", "errors"): Cell(1, .1, 0)}
        self.assertEqual(ask(full(none=[("n0", "none", one), ("n1", "none", one), ("n2", "none", {})]))["verdict"], "passed")
        self.assertEqual(ask(full(none=[(f"n{i}", "none", one) for i in range(3)]))["verdict"], "failed")

    def test_a_missing_run_is_void(self):
        for lost in ("a", "none"):
            r = ask(full(**{lost: [fake_run(lost, 0), fake_run(lost, 1)]}))
            self.assertEqual((r["verdict"], len(r["void"])), ("void", 1))
            self.assertNotIn("score", r)
        self.assertEqual(ask([])["verdict"], "void")
        self.assertIn("quote-same: 0 runs, not 3", judge(full(), shuffles=1, target=TARGET)["void"])

    def test_a_fault_that_does_nothing_is_void(self):
        r = ask(full(c=[(f"c-{s}", "c", {}) for s in range(3)]))
        self.assertEqual((r["verdict"], len(r["void"])), ("void", 3))

    def test_our_own_tools_are_not_the_shop(self):
        self.assertEqual(set(shop_only({"tempo": {}, "frontend": {}, "load-generator": {}, "kube-proxy": {}})), {"frontend"})


if __name__ == "__main__":
    unittest.main()
