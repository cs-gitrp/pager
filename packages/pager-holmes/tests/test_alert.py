from pager_holmes import alert


def test_it_needs_two_minutes_in_a_row():
    calm = {i: 0.01 for i in range(10)}
    much = lambda v, n: v > n + 0.03                                                  # noqa: E731
    assert alert.since(calm | {10: 0.5, 11: 0.01, 12: 0.01}, much) is None
    assert alert.since(calm | {10: 0.5, 11: 0.4, 12: 0.01}, much) == (0.01, 10)
    assert alert.since({0: 0.0, 1: 0.9, 2: 0.9}, much) is None                       # too little seen to know what's normal


def test_it_says_what_it_saw_and_nothing_else(monkeypatch):
    now = 1798706000
    def series(_w, q):
        if "checkout" in q or "histogram" in q:
            return {now - 60 * i: 1.0 for i in range(20)}
        return {now - 60 * i: 0.2 if i < 6 else 0.001 for i in range(20)}
    monkeypatch.setattr(alert, "series", series)
    text = alert.alert({"now": now})
    assert text.count("\n- ") == 1 and "frontend: up to 20% of requests fail since 08:28 UTC (normally 0.1%)" in text
    monkeypatch.setattr(alert, "series", lambda _w, _q: {now - 60 * i: 1.0 for i in range(20)})
    assert alert.alert({"now": now}) is None
