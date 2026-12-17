import unittest
from scripts.block_f_release_guard import ORIGINAL, PIN, check


class Releases(unittest.TestCase):
    def test_original(self):
        for candidate in (PIN, "later"):
            self.assertEqual(check(ORIGINAL, candidate, PIN, PIN, True, True), "verify")
        for args in [
            ("", "", True, True),
            ("moved", "moved", True, True),
            (PIN, "", True, True),
            (PIN, PIN, False, True),
            (PIN, PIN, True, False),
            (PIN, "other", True, True),
        ]:
            self.assertRaises(ValueError, check, ORIGINAL, "later", *args)

    def test_new(self):
        tag = "block-f-v1.1-final"
        for published in ("", "sha"):
            self.assertEqual(check(tag, "sha", published, "", True, True), "create")
        self.assertEqual(check(tag, "later", "sha", "sha", True, True), "verify")
        self.assertRaises(ValueError, check, tag, "sha", "another", "", True, True)
        self.assertRaises(ValueError, check, "bad", "sha", "", "", True, True)
