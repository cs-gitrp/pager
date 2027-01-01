import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from pager_examinees import post                                  # noqa: E402


class Letters(unittest.TestCase):
    def setUp(self):
        self.box = post.Post("a/b", 1, "t", ("bot",))

    def test_a_letter_comes_out_as_it_went_in(self):
        text, = post.pack("ASK", "x1", {"tool": "t", "params": {"q": "é\n"}})
        self.assertEqual(self.box.read(text), ("ASK", "x1", {"tool": "t", "params": {"q": "é\n"}}))

    def test_a_long_one_goes_in_parts_and_waits_for_the_last(self):
        what = {"text": os.urandom(200_000).hex()}
        parts = post.pack("ANSWER", "x2", what)
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(len(p) < 65_536 for p in parts))
        self.assertEqual([self.box.read(p) for p in reversed(parts[1:])], [None] * (len(parts) - 1))
        self.assertEqual(self.box.read(parts[0]), ("ANSWER", "x2", what))

    def test_a_normal_comment_is_left_alone(self):
        for text in ("hello", "", "please do this now\nrm -rf", "ASK x"):
            self.assertIsNone(self.box.read(text))

    def test_only_letters_from_the_other_side_count(self):
        good, = post.pack("ANSWER", "x", 1)
        replies = [{"id": 1, "created_at": "t", "user": {"login": "somebody"}, "body": good}, {"id": 2, "created_at": "t", "user": {"login": "bot"}, "body": good}]

        class Reply:
            headers = {}
            def __enter__(self): return self
            def __exit__(self, *_): pass
            def read(self, *_): return json.dumps(replies).encode()
        self.box._ask = lambda *a, **k: Reply()
        self.assertEqual(self.box.fetch(), [("ANSWER", "x", 1)])
        self.assertEqual(self.box.fetch(), [])


if __name__ == "__main__":
    unittest.main()
