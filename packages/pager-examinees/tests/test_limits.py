import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from pager_examinees.claude_code import SETTINGS, may_start, read_usage      # noqa: E402

SAID = "You are currently using your subscription\n\nCurrent session: 5% used · resets 8pm\nCurrent week (all models): 69% used · day 6 of 7\nCurrent week (Fable): 0% used"


class Limits(unittest.TestCase):
    def test_reads_what_is_used(self):
        self.assertEqual(read_usage(SAID), {"session": 5, "week": 69})

    def test_without_a_reading_nothing_starts(self):
        with self.assertRaises(RuntimeError):
            read_usage("something else")

    def test_when_it_may_start(self):
        self.assertIsNone(may_start({"session": 49, "week": 24}, 2, False))
        self.assertIsNotNone(may_start({"session": 50, "week": 0}, 0, False))
        self.assertIsNotNone(may_start({"session": 0, "week": 25}, 0, False))
        self.assertIsNone(may_start({"session": 5, "week": 69}, 0, True))
        self.assertIsNotNone(may_start({"session": 0, "week": 0}, 3, True))          # three a day, whatever was allowed

    def test_nothing_can_show_up_elsewhere(self):
        self.assertFalse(SETTINGS["enableArtifact"] or SETTINGS["autoUploadSessions"] or SETTINGS["remoteControlAtStartup"])
        self.assertTrue(SETTINGS["disableRemoteControl"] and SETTINGS["disableClaudeAiConnectors"])


if __name__ == "__main__":
    unittest.main()
