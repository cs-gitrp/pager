import unittest

from pager_proof.fixed import outcome

CALM = [0.0] * 10
FAST = [28, 27, 29, 28, 28, 27, 28, 29, 28, 28]


def shop(errors=None, slow=None):
    n = 14
    part = {"traffic": {"calm": [300] * 10, "trouble": [300] * n}, "errors": {"calm": CALM, "trouble": errors or [0.0] * n}, "p95": {"calm": FAST, "trouble": slow or [28] * n}}
    return dict.fromkeys(("frontend", "frontend-proxy", "checkout"), part)


def test_healed_and_when():
    r = outcome(shop(slow=[1000] * 5 + [28] * 9), 4)
    assert (r["result"], r["back_after"], r["hurt"]) == ("healed", 1, None)


def test_no_change():
    assert outcome(shop(slow=[1000] * 14), 4)["result"] == "no change"


def test_worse():
    assert outcome(shop(slow=[1000] * 4 + [2500] * 10), 4)["result"] == "worse"
    assert outcome(shop(errors=[0.3] * 4 + [0.5] * 10), 4)["result"] == "worse"


def test_healed_at_a_price():
    r = outcome(shop(errors=[0.0] * 5 + [0.4, 0.3] + [0.0] * 7, slow=[1000] * 6 + [28] * 8), 4)
    assert r["result"] == "healed" and r["hurt"]["signal"] == "errors" and r["hurt"]["value"] == 0.4


def test_a_closed_shop_is_not_healthy():
    n = None
    s = shop(slow=[1000] * 4 + [n] * 10, errors=[0.0] * 4 + [n] * 10)
    assert outcome(s, 4)["result"] == "worse"


def test_comes_back_only_if_it_stays():
    r = outcome(shop(slow=[1000] * 4 + [28, 28, 28, 28, 28, 1000, 1000, 1000, 1000, 1000]), 4)
    assert r["result"] == "no change"


def test_nothing_measured_is_no_answer():
    assert outcome({}, 4)["result"] == "void"


def test_the_speed_of_failing_is_no_measure():
    r = outcome(shop(errors=[1.0] * 4 + [0.0] * 10, slow=[9] * 4 + [300] * 10), 4)          # failing took 9 ms, working takes 300: better, though not well
    assert r["result"] == "better, not well" and r["hurt"] is None and r["left"][0]["value"] == 300


def test_minutes_nobody_got_through_are_the_gravest_cost():
    r = outcome(shop(slow=[1000] * 14, errors=[0.0] * 4 + [None] * 2 + [0.0] * 8), 4)
    assert r["result"] == "no change" and r["hurt"] == {"part": r["hurt"]["part"], "signal": "shut", "minutes": 2}


def test_bad_good_bad_is_not_healed():
    """Only two bad minutes in a row used to count, so two bad ones in the last three passed for healed."""
    def shop(last):
        return {"checkout": {"errors": {"calm": [0.0] * 8, "trouble": [.3] * 4 + [0.0] * 5 + last}, "traffic": {"calm": [70] * 8, "trouble": [70] * 12}}}
    assert outcome(shop([0.0, 0.0, 0.0]), 4)["result"] == "healed"
    assert outcome(shop([0.0, .3, 0.0]), 4)["result"] == "healed"          # one bad minute alone is luck
    assert outcome(shop([.3, 0.0, .3]), 4)["result"] != "healed"
    assert outcome(shop([0.0, None, .3]), 4)["result"] != "healed"         # a minute in which nobody got through is a bad one


def load_tests(_loader, tests, _pattern):
    """These are plain functions, and the check on GitHub only knows classes: until 1 Jan 2027 it ran none of them and said OK."""
    tests.addTests(unittest.FunctionTestCase(f) for name, f in globals().items() if name.startswith("test_"))
    return tests
