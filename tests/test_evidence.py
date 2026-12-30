import unittest, os, tempfile, base64, uuid
from unittest.mock import patch
from pathlib import Path
import evidence, memory, ledger
from app import EXAMPLE


class Evidence(unittest.TestCase):
    def load(self, name):
        return evidence.extract(
            name, base64.b64encode(Path("examples", name).read_bytes()).decode()
        )

    def test_page_and_row(self):
        for name, ref in [("statement.pdf", "p. 1"), ("advice.xlsx", "Payout · row 2")]:
            hits = evidence.retrieve(dict([self.load(name)]), "Which refund?", "hold")
            self.assertEqual(hits[0]["location"], ref)
            self.assertIn("R-448", hits[0]["excerpt"])

    def test_change_of_subject(self):
        docs = dict([self.load("advice.xlsx")])
        hits = evidence.retrieve(
            docs, "And what about the fee?", "Was the H-912 hold deducted?"
        )
        self.assertEqual([hit["location"] for hit in hits], ["Payout · row 3"])
        self.assertFalse(evidence.retrieve(docs, "Any shipping?", "hold"))
        self.assertIn(
            "H-912", evidence.retrieve(docs, "What about that?", "hold")[0]["excerpt"]
        )

    def test_unsupported(self):
        for name in ["bad.pdf", "a.xlsx", "a.exe", "../x.pdf"]:
            with self.assertRaises(ValueError):
                evidence.extract(name, "aaaa")

    def test_independent_review(self):
        for batch in ledger.parse(EXAMPLE):
            result = ledger.inspect(EXAMPLE, batch, [])
            evidence.review(result, [])
            result["count"] += 1
            with self.assertRaises(ValueError):
                evidence.review(result, [])

    def test_bad_citation(self):
        with patch(
            "agent.request", return_value={"message": {"content": '{"choice":"9"}'}}
        ):
            with self.assertRaises(ValueError):
                evidence.analyst([{"excerpt": "hello"}], "question")

    def test_reopen_and_clear(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.dict(os.environ, KUSURI_HOME=folder),
        ):
            key = memory.key(uuid.uuid4().hex, [])
            memory.access(key, [], "attach", self.load("advice.xlsx"))
            memory.access(key, [], "save", {"question": "hold?"})
            current = memory.access(key, [])
            self.assertEqual(current["history"][0]["question"], "hold?")
            self.assertEqual(
                current["store"],
                "PostgreSQL" if os.getenv("DATABASE_URL") else "SQLite",
            )
            other = memory.access(key, ["H-912"])
            self.assertFalse(other["history"])
            self.assertEqual(other["documents"], current["documents"])
            self.assertFalse(memory.access(key + "other", [])["documents"])
            memory.access(key, [], "attach", self.load("statement.pdf"))
            self.assertFalse(memory.access(key, [])["history"])
            memory.access(key, [], "clear")
            self.assertFalse(memory.access(key, [])["documents"])
