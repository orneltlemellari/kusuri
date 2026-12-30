import math
import random
import unittest
from unittest.mock import patch

import agent
import app
import ledger


class Rules(unittest.TestCase):
    def setUp(self):
        self.cases = ledger.parse(app.EXAMPLE)
        self.rows = self.cases["KS-1042"]

    def test_states(self):
        self.assertEqual(
            [ledger.reconcile(r)["state"] for r in self.cases.values()],
            ["Ambiguous", "Candidate", "Unresolved", "Balanced", "Overpaid"],
        )

    def test_exact(self):
        a = ledger.reconcile(self.rows)
        self.assertEqual(
            (a["gap"], a["paths"]), (8400, [["H-912"], ["F-217", "R-448"]])
        )
        self.assertEqual(a["split"], {"id": "F-217", "yes": 1, "no": 1})

    def test_what_if(self):
        self.assertEqual(ledger.inspect(app.EXAMPLE, "KS-1042", ["H-912"])["count"], 1)
        self.assertEqual(
            ledger.inspect(app.EXAMPLE, "KS-1042", ["H-912", "F-217"])["count"], 0
        )
        self.assertEqual(ledger.reconcile(self.rows)["count"], 2)

    def test_scope(self):
        for excluded in [["S-301"], ["F-218"], ["unknown"], None, {}]:
            with self.assertRaises(ValueError):
                ledger.inspect(app.EXAMPLE, "KS-1042", excluded)

    def test_bad_csv(self):
        for line in [
            "KS-1042,S-301,refund,1.00",
            "A,A,deposit,5.00",
            "KS-1042,Z,fee,1.009",
            "KS-1042,Z,fee,0.00",
            "KS-1042,Z,fee,-1.00",
            "KS-1042,Z,USD,1.00",
        ]:
            with self.assertRaises(ValueError):
                ledger.parse(app.EXAMPLE + line)

    def test_bound(self):
        data = "batch,id,kind,eur\nA,S,sale,1.08\nA,B,deposit,1.00\n" + "".join(
            f"A,C{i},fee,0.01\n" for i in range(16)
        )
        a = ledger.reconcile(ledger.parse(data)["A"])
        self.assertEqual(a["count"], math.comb(16, 8))
        self.assertEqual(len(a["paths"]), 8)
        self.assertEqual(a["split"]["yes"], 6435)
        with self.assertRaises(ValueError):
            ledger.parse(data + "A,X,fee,0.01")

    def test_random_vs_dynamic_program(self):
        rng = random.Random(2026)
        for _ in range(250):
            gap = rng.randrange(1, 50)
            values = [rng.randrange(1, 20) for i in range(rng.randrange(10))]
            ways = [1] + [0] * gap
            for value in values:
                for i in range(gap, value - 1, -1):
                    ways[i] += ways[i - value]
            rows = [
                {"kind": "sale", "id": "A", "cents": 100 + gap},
                {"kind": "deposit", "id": "B", "cents": 100},
            ] + [
                {"kind": "fee", "id": str(i), "cents": x} for i, x in enumerate(values)
            ]
            self.assertEqual(ledger.reconcile(rows)["count"], ways[-1])

    def test_wrong_planner_cannot_change_state(self):
        for first in ledger.TOOLS:
            steps = iter([first, "combine", "finish"])
            report = agent.investigate(
                self.rows, [], "inspect", lambda *_, steps=steps: next(steps)
            )
            self.assertEqual(report["state"], "Ambiguous")

    def test_planner_bound(self):
        report = agent.investigate(
            self.rows, [], "inspect", lambda g, o, choices, t: choices[0]
        )
        self.assertEqual(len(report["trace"]), 4)
        self.assertEqual(report["trace"][-1]["tool"], "combine")

    def test_counterfactual_support(self):
        for category, number in [("hold", 1), ("fee", 1), ("refund", 1), ("delay", 0)]:

            def pick(g, o, c, t, first=category):
                return (
                    "finish"
                    if "finish" in c
                    else "combine"
                    if "combine" in c
                    else first
                )

            result = agent.investigate(self.rows, [], "check", pick)
            self.assertTrue(result["summary"].startswith(f"{number} of 2 paths"))

    def test_unknown_tool(self):
        with self.assertRaises(ValueError):
            agent.investigate(self.rows, [], "inspect", lambda *_: "modify")

    def test_malformed_ollama(self):
        with (
            patch.object(
                agent,
                "request",
                return_value={"message": {"content": '{"tool":"hold","amount":12}'}},
            ),
            self.assertRaises(ValueError),
        ):
            agent.choose("inspect", [{}], ["hold"], 5)

    def test_redacted_model_context(self):
        def spy(goal, obs, choices, t):
            self.assertNotIn("F-217", str(obs))
            return (
                "finish"
                if "finish" in choices
                else "combine"
                if "combine" in choices
                else "fee"
            )

        agent.investigate(self.rows, [], "inspect", spy)
