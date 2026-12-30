import unittest

from app import EXAMPLE
from ledger import inspect
from verify import verify


class Export(unittest.TestCase):
    def setUp(self):
        self.case = {
            "version": 1,
            "currency": "EUR",
            "batch": "KS-1042",
            "excluded": [],
            "analysis": inspect(EXAMPLE, "KS-1042", []),
        }

    def test_valid(self):
        self.case["analysis"]["batch"] = "KS-1042"
        self.assertEqual(verify(self.case, EXAMPLE), "Ambiguous")

    def test_changed_total(self):
        self.case["analysis"]["gap"] += 1
        with self.assertRaisesRegex(ValueError, "gap"):
            verify(self.case, EXAMPLE)

    def test_changed_source(self):
        with self.assertRaises(ValueError):
            verify(self.case, EXAMPLE.replace("820.00", "810.00"))

    def test_stale_exclusion(self):
        self.case["excluded"] = ["H-912"]
        with self.assertRaises(ValueError):
            verify(self.case, EXAMPLE)
