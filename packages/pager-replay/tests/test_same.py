import json
import unittest

from pager_replay.front import not_later, with_now
from pager_replay.play import packed_keys
from pager_replay.same import judge, lines, numbers, same, words

V = lambda v, t=100, **m: {"metric": m, "value": [t, str(v)]}


class Same(unittest.TestCase):
    def test_numbers_within_one_percent(self):
        self.assertIsNone(numbers([V(100, a="x")], [V(100.9, a="x")]))
        self.assertIn("number", numbers([V(100, a="x")], [V(102, a="x")]))
        self.assertIsNone(numbers([V("NaN", a="x")], [V("NaN", a="x")]))
        self.assertIn("number", numbers([V("NaN", a="x")], [V(0, a="x")]))
        self.assertIn("moments", numbers([V(1, 100, a="x")], [V(1, 115, a="x")]))
        self.assertIn("series", numbers([V(1, a="x")], [V(1, a="x"), V(1, a="y")]))

    def test_lines_cut_off_at_the_limit(self):
        s = lambda *rows: [{"stream": {"app": "x"}, "values": [list(r) for r in rows]}]
        self.assertIsNone(lines(s(("3", "c"), ("2", "b")), s(("2", "b"), ("3", "c")), 100))
        self.assertIsNone(lines(s(("3", "c"), ("1", "a")), s(("3", "c"), ("1", "b")), 2))             # the oldest moment holds more than fit
        self.assertIn("lines", lines(s(("3", "c"), ("1", "a")), s(("3", "c"), ("1", "b")), 100))      # nothing was cut: a line is missing
        self.assertIn("lines", lines(s(("3", "c"), ("1", "a")), s(("3", "d"), ("1", "a")), 2))

    def test_ages(self):
        self.assertIsNone(words("web   1/1  Running  0  5m12s", "web 1/1 Running  0 5m2s", 10))
        self.assertIn("age", words("web 1/1 Running 0 5m12s", "web 1/1 Running 0 9m2s", 10))
        self.assertIsNone(words("web 24m", "web 23m", 1))                                             # one step of its own unit
        self.assertIn("live", words("web 1/1 Running 0 5m", "web 0/1 Error 0 5m", 10))
        self.assertIn("lines", words("a\nb", "a", 0))
        self.assertIsNone(words('resourceVersion: "12"\nx: 1', 'resourceVersion: "99"\nx: 1', 0))
        self.assertIn("live", words("cpu: 200m of 1", "cpu: 200m of 2", 500))

    def test_traces(self):
        q = {"store": "tempo", "path": "/api/v2/traces/ab", "params": {}}
        t = lambda *ids: {"ok": True, "text": json.dumps({"trace": {"resourceSpans": [{"resource": {}, "scopeSpans": [{"spans": [{"spanId": i} for i in ids]}]}]}})}
        self.assertIsNone(same(q, t("1", "2"), t("2", "1")))
        self.assertIn("1 only live", same(q, t("1", "2"), t("1")))

    def test_judge_leaves_out_what_live_is_unsure_of(self):
        q = lambda i: {"id": str(i), "store": "prometheus", "path": "/api/v1/query", "params": {}}
        a = lambda i, v: {"id": str(i), "ok": True, "at": 0, "text": json.dumps({"data": {"resultType": "vector", "result": [V(v)]}})}
        got = judge({"now": 0, "questions": [q(0), q(1), q(2)]}, [a(0, 1), a(1, 1), a(2, 1)], [a(0, 1), a(1, 5), a(2, 1)], [a(0, 1), a(1, 5), a(2, 9)])
        self.assertEqual((got["counted"], got["same"], len(got["live itself unsure"]), got["misses"][0]["id"]), (2, 1, 1, "2"))
        self.assertFalse(got["passed"])


class Playing(unittest.TestCase):
    def test_now(self):
        self.assertEqual(with_now("/api/v1/query", {"query": ["up"]}, 50)["time"], ["50"])
        self.assertEqual(with_now("/api/v1/query", {"time": ["7"]}, 50)["time"], ["7"])
        self.assertEqual(with_now("/loki/api/v1/query_range", {}, 7200)["start"], [str(3600 * 10**9)])
        self.assertEqual(with_now("/api/search", {"q": ["{}"]}, 7200)["end"], ["7200"])
        self.assertNotIn("start", with_now("/api/v2/traces/ab", {}, 7200))

    def test_nobody_looks_past_the_end(self):
        now = 1798724658
        for late in (str(now + 90), f"{now + 90}.5", "2026-12-31T13:50:00Z", "2026-12-31T13:50:00+00:00"):
            self.assertEqual(not_later({"end": [late]}, now)["end"], [str(now)], late)
        self.assertEqual(not_later({"end": [str((now + 90) * 10**9)]}, now)["end"], [str(now * 10**9)])
        for fine in ("2026-12-31T13:44:18Z", str(now - 5), str((now - 5) * 10**9), "yesterday"):
            self.assertEqual(not_later({"end": [fine], "query": ["up"]}, now), {"end": [fine], "query": ["up"]}, fine)

    def test_no_secret_is_packed(self):
        import base64
        kv = lambda k, rev: {"key": base64.b64encode(k.encode()).decode(), "value": "eA==", "mod_revision": rev}
        got = packed_keys({"kvs": [kv("/registry/pods/a", 9), kv("/registry/secrets/default/x", 2), kv("/registry/events/b", 3)]})
        self.assertEqual([base64.b64decode(g["key"]).decode() for g in got], ["/registry/events/b", "/registry/pods/a"])


if __name__ == "__main__":
    unittest.main()
