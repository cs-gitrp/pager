from pager_proof.fixed import outcome

CALM = [0.0] * 10
FAST = [28, 27, 29, 28, 28, 27, 28, 29, 28, 28]


def shop(errors=None, slow=None):
    n = 14
    part = {"traffic": {"calm": [300] * 10, "trouble": [300] * n}, "errors": {"calm": CALM, "trouble": errors or [0.0] * n}, "p95": {"calm": FAST, "trouble": slow or [28] * n}}
    return {p: part for p in ("frontend", "frontend-proxy", "checkout")}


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
