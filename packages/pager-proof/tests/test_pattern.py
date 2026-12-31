import random
import unittest
from pager_proof.pattern import Cell, cell, cell_gap, distance, pattern, swapped
from pager_proof.repeat import auc, judge


def noisy(level, n, rng, spread=0.05):
    return [level * (1 + rng.uniform(-spread, spread)) for _ in range(n)]


def fake_run(fault, seed):
    """Five services; a fault moves some of them, later ones later."""
    rng, series = random.Random(seed), {}
    hit = {"a": {"s1": 0, "s2": 1, "frontend": 2}, "b": {"s3": 0, "frontend": 1}, "c": {"s1": 0, "s4": 3, "frontend": 4}, "none": {}}[fault]
    for s in ("s1", "s2", "s3", "s4", "frontend"):
        slow = noisy(100, 12, rng)
        if s in hit:
            slow = [x * 6 if m >= hit[s] else x for m, x in enumerate(slow)]
        series[s] = {"slowness": {"calm": noisy(100, 10, rng), "trouble": slow},
                     "traffic": {"calm": noisy(40, 10, rng), "trouble": noisy(40, 12, rng)}}
    return f"{fault}-{seed}", fault, pattern(series)


class Pattern(unittest.TestCase):
    def test_flat_stays_out(self):
        self.assertIsNone(cell("errors", [0] * 10, [0] * 12))
        self.assertIsNone(cell("slowness", [100, 104, 98, 101, 99], [103, 97, 102, 100]))

    def test_one_odd_minute_is_not_a_failure(self):
        self.assertIsNone(cell("slowness", [100] * 10, [100, 900, 100, 100]))

    def test_direction_and_onset(self):
        up = cell("errors", [0] * 10, [0, 0, .3, .3, .3])
        self.assertEqual((up.direction, up.onset), (1, 2))
        down = cell("traffic", [40] * 10, [40, 1, 0, 0])
        self.assertEqual((down.direction, down.onset), (-1, 1))

    def test_missing_minutes(self):
        self.assertIsNone(cell("errors", [None] * 10, [1, 1, 1]))
        self.assertEqual(cell("errors", [0] * 10, [None, .5, .5]).onset, 1)

    def test_a_restart_counts_at_once(self):
        self.assertEqual(cell("restarts", [0] * 10, [0, 1, 1]).onset, 1)

    def test_gap(self):
        a = Cell(1, 4.0, 1)
        self.assertEqual(cell_gap(a, a), 0)
        self.assertEqual(cell_gap(a, None), 1)
        self.assertEqual(cell_gap(a, Cell(-1, 4.0, 1)), 1)
        self.assertTrue(0 < cell_gap(a, Cell(1, 5.0, 2)) < 1)

    def test_order(self):
        a = {("x", "errors"): Cell(1, 4, 0), ("y", "errors"): Cell(1, 4, 3)}
        b = {("x", "errors"): Cell(1, 4, 3), ("y", "errors"): Cell(1, 4, 0)}
        self.assertEqual(swapped(a, a), 0)
        self.assertEqual(swapped(a, b), 1)
        self.assertEqual(distance(a, a), 0)
        self.assertEqual(distance({}, {}), 0)
        self.assertEqual(distance(a, {}), 1)


class Judge(unittest.TestCase):
    def test_auc(self):
        self.assertEqual(auc([1, 2], [3, 4]), 1)
        self.assertEqual(auc([3, 4], [1, 2]), 0)
        self.assertEqual(auc([1], [1]), 0.5)

    def test_tells_faults_apart(self):
        runs = [fake_run(f, s) for f in "abc" for s in range(3)] + [fake_run("none", s) for s in range(3)]
        r = judge(runs, shuffles=300)
        self.assertTrue(r["passed"], r)
        self.assertLess(r["shuffled_best"], r["score"])

    def test_fails_when_nothing_repeats(self):
        """Labels that say nothing about what happened must not pass."""
        runs = [(f"{n}", lab, fake_run("abc"[n % 3], n)[2]) for n, lab in enumerate("aaabbbccc")]
        runs += [fake_run("none", s) for s in range(3)]
        self.assertFalse(judge(runs, shuffles=300)["passed"])

    def test_a_noisy_calm_copy_fails_it(self):
        runs = [fake_run(f, s) for f in "abc" for s in range(3)] + [("calm", "none", fake_run("a", 9)[2])]
        self.assertFalse(judge(runs, shuffles=50)["passed"])


if __name__ == "__main__":
    unittest.main()
